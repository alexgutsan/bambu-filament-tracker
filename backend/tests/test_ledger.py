"""Tests de integración: reglas de stock sobre una base de datos real."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import ledger
from app.db.models import (
    LedgerEntry,
    LedgerType,
    Printer,
    PrintJob,
    PrintResult,
    Spool,
    StockStatus,
)
from app.domain.consumption import Consumption, StockError


def new_spool(session, color="negro", grams=1000) -> Spool:
    return ledger.create_spool(
        session,
        material="PLA",
        color_name=color,
        color_hex="#000000",
        brand="Bambu Lab",
        initial_grams=grams,
    )


def import_job(session, printer_id=1) -> tuple[PrintJob, bool]:
    """El trabajo de la especificación: negro 100 + 5 g, rojo 50 + 7 g."""
    return ledger.register_job(
        session,
        printer_id=printer_id,
        external_job_id="trabajo-1",
        name="Maceta",
        finished_at=datetime(2026, 12, 29, 10, tzinfo=UTC),
        result=PrintResult.SUCCESS,
        consumptions=[
            Consumption("PLA negro", 105),
            Consumption("PLA rojo", 57),
        ],
    )


@pytest.fixture
def scenario(session):
    """Una impresora, dos bobinas de 1000 g y un trabajo sin descontar."""
    session.add(Printer(name="Mi P2S", model="P2S"))
    session.flush()
    black, red = new_spool(session), new_spool(session, "rojo")
    job, _ = import_job(session)
    session.commit()
    return black, red, job


def apply(session, job, *spools) -> None:
    pairs = zip(job.usages, spools, strict=True)
    ledger.apply_job(session, job.id, {usage.id: [spool.id] for usage, spool in pairs})
    session.commit()


def entries(session, type_: LedgerType) -> list[LedgerEntry]:
    query = select(LedgerEntry).where(LedgerEntry.type == type_)
    return list(session.scalars(query.order_by(LedgerEntry.id)))


def assert_ledger_matches(session) -> None:
    """Los gramos de cada bobina deben ser la suma de sus movimientos."""
    session.expire_all()  # Obliga a leer de la base de datos, no de memoria.
    for spool in session.scalars(select(Spool)):
        total = session.scalar(
            select(func.sum(LedgerEntry.delta_grams)).where(
                LedgerEntry.spool_id == spool.id
            )
        )
        assert spool.remaining_grams == total


# --- Alta e importación ---


def test_una_bobina_nueva_empieza_con_su_movimiento_inicial(session):
    spool = new_spool(session)
    session.commit()

    assert spool.remaining_grams == Decimal("1000.00")
    assert [e.delta_grams for e in entries(session, LedgerType.INITIAL)] == [1000]
    assert_ledger_matches(session)


def test_importar_no_descuenta_hasta_confirmar(session, scenario):
    black, red, job = scenario

    assert job.stock_status == StockStatus.PENDING
    assert (black.remaining_grams, red.remaining_grams) == (1000, 1000)


def test_el_mismo_id_en_otra_impresora_es_otro_trabajo(session, scenario):
    session.add(Printer(name="Otra", model="P2S"))
    session.flush()

    _, created = import_job(session, printer_id=2)

    assert created


# --- Descuento ---


def test_ejemplo_de_la_especificacion(session, scenario):
    black, red, job = scenario

    apply(session, job, black, red)

    assert (black.remaining_grams, red.remaining_grams) == (895, 943)
    deltas = [e.delta_grams for e in entries(session, LedgerType.CONSUMPTION)]
    assert deltas == [-105, -57]
    assert_ledger_matches(session)


def test_reimportar_no_vuelve_a_descontar(session, scenario):
    black, red, job = scenario
    apply(session, job, black, red)

    same_job, created = import_job(session)
    session.commit()

    assert (same_job.id, created) == (job.id, False)
    assert session.scalar(select(func.count()).select_from(PrintJob)) == 1
    assert (black.remaining_grams, red.remaining_grams) == (895, 943)


def test_no_se_puede_descontar_dos_veces(session, scenario):
    black, red, job = scenario
    apply(session, job, black, red)

    with pytest.raises(StockError, match="ya está descontado"):
        apply(session, job, black, red)
    session.rollback()

    assert black.remaining_grams == 895


def test_dos_descuentos_a_la_vez_solo_cuentan_uno(engine, session, scenario):
    black, red, job = scenario
    job_id = job.id
    spools = {job.usages[0].id: [black.id], job.usages[1].id: [red.id]}
    session.commit()  # Libera la base de datos para los otros hilos.

    def try_apply(_):
        try:
            with Session(engine) as other, other.begin():
                ledger.apply_job(other, job_id, spools)
            return "descontado"
        except StockError:
            return "rechazado"

    with ThreadPoolExecutor(4) as pool:
        results = sorted(pool.map(try_apply, range(4)))

    assert results == ["descontado"] + ["rechazado"] * 3
    assert_ledger_matches(session)
    assert (black.remaining_grams, red.remaining_grams) == (895, 943)


def test_si_falla_una_bobina_no_se_descuenta_ninguna(session, scenario):
    black, _, job = scenario
    first, second = job.usages

    with pytest.raises(StockError, match="No existe la bobina"):
        ledger.apply_job(session, job.id, {first.id: [black.id], second.id: [999]})
    session.rollback()

    assert black.remaining_grams == 1000
    assert job.stock_status == StockStatus.PENDING
    assert entries(session, LedgerType.CONSUMPTION) == []


def test_exige_una_bobina_por_filamento(session, scenario):
    black, _, job = scenario

    with pytest.raises(StockError, match="cada filamento"):
        ledger.apply_job(session, job.id, {job.usages[0].id: [black.id]})


def test_dos_filamentos_pueden_salir_de_la_misma_bobina(session, scenario):
    black, _, job = scenario

    apply(session, job, black, black)

    assert black.remaining_grams == 1000 - 105 - 57
    assert_ledger_matches(session)


# --- La bobina se acaba durante la impresión ---


@pytest.fixture
def split_job(session, scenario):
    """105 g de negro con dos bobinas: quedaban 40 g en la primera."""
    black, red, job = scenario
    almost_empty = new_spool(session, grams=40)
    session.commit()
    first, second = job.usages
    ledger.apply_job(
        session,
        job.id,
        {first.id: [almost_empty.id, black.id], second.id: [red.id]},
    )
    session.commit()
    return almost_empty, black, job


def test_la_segunda_bobina_aporta_lo_que_falta(session, split_job):
    almost_empty, black, _ = split_job

    assert (almost_empty.remaining_grams, black.remaining_grams) == (0, 935)
    deltas = [e.delta_grams for e in entries(session, LedgerType.CONSUMPTION)]
    assert deltas == [-40, -65, -57]
    assert_ledger_matches(session)


def test_revertir_devuelve_a_cada_bobina_lo_suyo(session, split_job):
    almost_empty, black, job = split_job

    ledger.revert_job(session, job.id, "Error")
    session.commit()

    assert (almost_empty.remaining_grams, black.remaining_grams) == (40, 1000)
    assert_ledger_matches(session)


def test_el_ajuste_se_aplica_a_la_ultima_bobina(session, split_job):
    almost_empty, black, job = split_job

    ledger.adjust_usage(session, job.usages[0].id, 95, "Pesado")
    session.commit()

    assert (almost_empty.remaining_grams, black.remaining_grams) == (0, 945)


def test_un_ajuste_no_devuelve_mas_de_lo_que_salio_de_la_bobina(session, split_job):
    _, _, job = split_job

    with pytest.raises(StockError, match="Revierte el trabajo"):
        ledger.adjust_usage(session, job.usages[0].id, 30, "Pesado")


def test_si_no_hay_gramos_suficientes_no_descuenta_nada(session, scenario):
    black, red, job = scenario
    small = new_spool(session, grams=40)
    session.commit()

    with pytest.raises(StockError, match="Faltan 65,00 g para «PLA negro»"):
        apply(session, job, small, red)
    session.rollback()

    assert (small.remaining_grams, red.remaining_grams) == (40, 1000)
    assert job.stock_status == StockStatus.PENDING


def test_un_ajuste_tampoco_deja_la_bobina_en_negativo(session, scenario):
    black, red, job = scenario
    apply(session, job, black, red)

    with pytest.raises(StockError, match="solo le quedan 895,00 g"):
        ledger.adjust_usage(session, job.usages[0].id, 2000, "Error")


# --- Ajuste ---


def test_ajustar_anota_solo_la_diferencia(session, scenario):
    black, red, job = scenario
    apply(session, job, black, red)

    ledger.adjust_usage(session, job.usages[0].id, 102.5, "Pesé el desecho")
    session.commit()

    assert black.remaining_grams == Decimal("897.50")
    [entry] = entries(session, LedgerType.ADJUSTMENT)
    assert entry.delta_grams == Decimal("2.50")
    assert "Pesé el desecho" in entry.note
    assert_ledger_matches(session)


def test_ajustar_al_mismo_valor_no_anota_nada(session, scenario):
    black, red, job = scenario
    apply(session, job, black, red)

    ledger.adjust_usage(session, job.usages[0].id, 105, "Sin cambios")
    session.commit()

    assert entries(session, LedgerType.ADJUSTMENT) == []


def test_no_se_ajusta_un_trabajo_sin_descontar(session, scenario):
    _, _, job = scenario

    with pytest.raises(StockError, match="Solo se puede ajustar"):
        ledger.adjust_usage(session, job.usages[0].id, 1, "Error")


# --- Trabajos ya contados ---


def test_un_trabajo_ya_contado_no_toca_las_bobinas(session, scenario):
    black, red, job = scenario

    ledger.skip_pending_jobs(session, 1)
    session.commit()

    session.refresh(job)
    assert job.stock_status == StockStatus.SKIPPED
    assert (black.remaining_grams, red.remaining_grams) == (1000, 1000)
    # Si fue un error, todavía se puede descontar.
    apply(session, job, black, red)
    assert (black.remaining_grams, red.remaining_grams) == (895, 943)


def test_marcar_los_pendientes_no_cambia_los_descontados(session, scenario):
    black, red, job = scenario
    apply(session, job, black, red)

    ledger.skip_pending_jobs(session, 1)
    session.commit()
    session.refresh(job)

    assert job.stock_status == StockStatus.APPLIED
    with pytest.raises(StockError, match="Reviértelo primero"):
        ledger.skip_job(session, job.id)


# --- Reversión ---


def test_revertir_devuelve_tambien_los_ajustes(session, scenario):
    black, red, job = scenario
    apply(session, job, black, red)
    ledger.adjust_usage(session, job.usages[0].id, 85, "Menos")

    ledger.revert_job(session, job.id, "Trabajo equivocado")
    session.commit()

    assert (black.remaining_grams, red.remaining_grams) == (1000, 1000)
    assert [e.delta_grams for e in entries(session, LedgerType.REVERSAL)] == [85, 57]
    assert_ledger_matches(session)


def test_no_se_puede_revertir_dos_veces(session, scenario):
    black, red, job = scenario
    apply(session, job, black, red)
    ledger.revert_job(session, job.id, "Error")
    session.commit()

    with pytest.raises(StockError, match="Solo se puede revertir"):
        ledger.revert_job(session, job.id, "Error")


def test_reimportar_un_trabajo_revertido_no_descuenta(session, scenario):
    black, red, job = scenario
    apply(session, job, black, red)
    ledger.revert_job(session, job.id, "Error")

    same_job, created = import_job(session)
    session.commit()

    assert (created, same_job.stock_status) == (False, StockStatus.REVERTED)
    assert black.remaining_grams == 1000


def test_revertir_permite_corregir_la_bobina_elegida(session, scenario):
    black, red, job = scenario
    apply(session, job, red, red)
    ledger.revert_job(session, job.id, "Elegí mal la bobina")
    session.commit()

    apply(session, job, black, red)
    assert (black.remaining_grams, red.remaining_grams) == (895, 943)

    # La segunda reversión solo devuelve lo que sigue descontado.
    ledger.revert_job(session, job.id, "Anulado")
    session.commit()
    assert (black.remaining_grams, red.remaining_grams) == (1000, 1000)
    assert_ledger_matches(session)


# --- Corrección de gramos ---


def test_corregir_los_gramos_de_una_bobina(session, scenario):
    black, _, _ = scenario

    ledger.correct_spool(session, black.id, "812.5", "La he pesado")
    session.commit()

    assert black.remaining_grams == Decimal("812.50")
    [entry] = entries(session, LedgerType.ADJUSTMENT)
    assert (entry.delta_grams, entry.job_id) == (Decimal("-187.50"), None)
    assert_ledger_matches(session)


@pytest.mark.parametrize(("grams", "reason"), [(-1, "Pesada"), (500, "  ")])
def test_rechaza_correcciones_no_validas(session, scenario, grams, reason):
    black, _, _ = scenario

    with pytest.raises(StockError):
        ledger.correct_spool(session, black.id, grams, reason)


# --- Protección del historial ---


@pytest.mark.parametrize(
    "sql", ["UPDATE stock_ledger SET delta_grams = 0", "DELETE FROM stock_ledger"]
)
def test_los_movimientos_no_se_modifican_ni_se_borran(session, scenario, sql):
    with pytest.raises(IntegrityError, match="solo admite movimientos nuevos"):
        session.execute(text(sql))


def test_eliminar_una_bobina_da_de_baja_lo_que_quedaba(session, scenario):
    black, _, _ = scenario

    ledger.delete_spool(session, black.id, "Humedad")
    session.commit()

    assert black.remaining_grams == 0
    [entry] = entries(session, LedgerType.ADJUSTMENT)
    assert (entry.delta_grams, entry.note) == (-1000, "Bobina eliminada: Humedad")
    assert_ledger_matches(session)
