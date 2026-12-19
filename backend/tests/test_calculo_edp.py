"""Motor del EDP con casos de resultado conocido (add-edp-review 1.1, RF-EDP-01)."""

from decimal import Decimal as D

import pytest

from app.edp.calculo import (
    AvanceSubEtapa,
    Condiciones,
    PartidaEdp,
    ReglaSubEtapa,
    calcular_edp,
    calcular_linea,
    calcular_totales,
)

MONTAJE = ReglaSubEtapa(1, "Montaje", D(60))
TORQUE = ReglaSubEtapa(2, "Apernado y torque", D(40), "Protocolo de torque firmado", D(70))


def _estructura(*avances: AvanceSubEtapa, precio: str = "1850000") -> PartidaEdp:
    return PartidaEdp(
        codigo="E-01",
        descripcion="Montaje de estructura metálica",
        unidad="t",
        cantidad_contrato=D(1000),
        precio_unitario=D(precio),
        sub_etapas=(MONTAJE, TORQUE),
        avances=avances,
    )


def test_precio_por_cantidad_con_documento_faltante() -> None:
    # 100 t montadas (60 % de pago) y torque al 50 % sin protocolo: se paga el 70 % de esa parte.
    linea = calcular_linea(
        _estructura(
            AvanceSubEtapa("IWP-111", 1, D(100), D(1)),
            AvanceSubEtapa("IWP-111", 2, D(100), D("0.5")),
        )
    )

    assert linea.cantidad_periodo == D("74.000")  # 60 + 100 × 0,5 × 0,4 × 0,7
    assert linea.monto_periodo == D(136_900_000)
    assert linea.pendiente_documento == D("6.000")  # 20 t de torque × 30 %
    assert linea.documentos_faltantes == ["Protocolo de torque firmado"]
    assert linea.pct_acumulado == D("7.40")
    assert not linea.sobre_contrato


def test_siguiente_periodo_paga_lo_pendiente_al_llegar_el_documento() -> None:
    linea = calcular_linea(
        _estructura(
            AvanceSubEtapa("IWP-111", 1, D(100), D(1), pagado_anterior=D(60)),
            AvanceSubEtapa(
                "IWP-111", 2, D(100), D(1), pagado_anterior=D(14), documento_presente=True
            ),
        )
    )

    assert linea.cantidad_anterior == D("74.000")
    assert linea.cantidad_periodo == D("26.000")
    assert linea.cantidad_acumulada == D("100.000")
    assert linea.monto_anterior + linea.monto_periodo == linea.monto_acumulado == D(185_000_000)
    assert linea.documentos_faltantes == []


def test_validar_parcial_paga_70_y_deja_30_pendiente() -> None:
    # Escenario "Validar parcial": OT valida al 70 % el torque sin protocolo de este período.
    torque = ReglaSubEtapa(2, "Apernado y torque", D(40))
    partida = PartidaEdp(
        "E-01", "Estructura", "t", D(1000), D(1_850_000), (MONTAJE, torque),
        (AvanceSubEtapa("IWP-111", 2, D(100), D(1), factor_validacion=D("0.7")),),
    )  # fmt: skip

    linea = calcular_linea(partida)

    assert linea.cantidad_periodo == D("28.000")  # 40 t × 70 %
    assert linea.detalle[0].pendiente_validacion == D("12.000")


def test_redondeo_comercial_en_pesos() -> None:
    linea = calcular_linea(
        _estructura(AvanceSubEtapa("IWP-1", 1, D(1), D(1) / D(1.2)), precio="1234567")
    )
    # 1 × 0,8333… × 0,6 = 0,5 t (3 decimales) × 1.234.567 = 617.283,5 → 617.284
    assert linea.cantidad_periodo == D("0.500")
    assert linea.monto_periodo == D(617_284)


def test_sobre_contrato_queda_marcado() -> None:
    partida = PartidaEdp(
        "P-01", "Piping", "m", D(10), D(1000), (ReglaSubEtapa(1, "Todo", D(100)),),
        (AvanceSubEtapa("IWP-9", 1, D(12), D(1)),),
    )  # fmt: skip
    assert calcular_linea(partida).sobre_contrato


def test_totales_en_pesos_con_reajuste_retencion_y_amortizacion() -> None:
    resultado = calcular_edp(
        [
            _estructura(
                AvanceSubEtapa("IWP-111", 1, D(100), D(1)),
                AvanceSubEtapa("IWP-111", 2, D(100), D("0.5")),
            )
        ],
        Condiciones(
            moneda="CLP",
            reajuste="uf",
            retencion_pct=D(5),
            amortizacion_pct=D(10),
            saldo_anticipo=D(200_000_000),
            uf_base=D(38_000),
            uf_corte=D(38_760),
            descuentos=D(500_000),
        ),
    )
    t = resultado.totales
    assert t.bruto == D(136_900_000)
    assert t.reajuste == D(2_738_000)  # +2 % de UF
    assert t.retencion == D(6_981_900)  # 5 % de 139.638.000
    assert t.amortizacion == D(13_690_000)  # 10 % del bruto
    assert t.neto == D(118_466_100)
    assert t.neto_clp is None


def test_amortizacion_con_tope_en_el_saldo_del_anticipo() -> None:
    lineas = [calcular_linea(_estructura(AvanceSubEtapa("IWP-1", 1, D(100), D(1))))]
    t = calcular_totales(lineas, Condiciones(amortizacion_pct=D(10), saldo_anticipo=D(5_000_000)))
    assert t.bruto == D(111_000_000)
    assert t.amortizacion == D(5_000_000)
    assert t.neto == D(106_000_000)


def test_contrato_en_uf_con_equivalente_en_pesos() -> None:
    partida = _estructura(
        AvanceSubEtapa("IWP-111", 1, D(100), D(1)),
        AvanceSubEtapa("IWP-111", 2, D(100), D("0.5")),
        precio="50",
    )
    resultado = calcular_edp(
        [partida],
        Condiciones(
            moneda="UF",
            reajuste="uf",
            retencion_pct=D(5),
            amortizacion_pct=D(10),
            saldo_anticipo=D(10_000),
            uf_corte=D(38_760),
        ),
    )
    t = resultado.totales
    assert t.bruto == D("3700.00")
    assert t.reajuste == 0  # el precio ya está en UF
    assert (t.retencion, t.amortizacion, t.neto) == (D("185.00"), D("370.00"), D("3145.00"))
    assert t.neto_clp == D(121_900_200)


@pytest.mark.parametrize(("avance", "factor"), [(D("1.2"), D(1)), (D(-1), D(1)), (D(1), D("1.5"))])
def test_avance_o_factor_fuera_de_rango(avance: D, factor: D) -> None:
    with pytest.raises(ValueError):
        calcular_linea(
            _estructura(AvanceSubEtapa("IWP-1", 1, D(1), avance, factor_validacion=factor))
        )


def test_sub_etapa_inexistente() -> None:
    with pytest.raises(ValueError, match="no tiene la sub-etapa 9"):
        calcular_linea(_estructura(AvanceSubEtapa("IWP-1", 9, D(1), D(1))))


def test_reajuste_uf_sin_valores_de_uf() -> None:
    with pytest.raises(ValueError, match="UF"):
        calcular_totales([], Condiciones(reajuste="uf"))
