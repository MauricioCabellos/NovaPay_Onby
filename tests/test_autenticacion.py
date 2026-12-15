import pytest

from src.autenticacion import autenticar_colaborador, cargar_colaboradores, validar_acceso

CORREO_VALIDO = "mauricio.cabellos@novapay.cl"


def test_autentica_colaborador_registrado():
    colaborador = autenticar_colaborador(CORREO_VALIDO)

    assert colaborador is not None
    assert colaborador["nombre"] == "Mauricio Cabellos"
    assert colaborador["area"] == "TI"


def test_autenticacion_ignora_mayusculas_y_espacios():
    colaborador = autenticar_colaborador("  MAURICIO.CABELLOS@NOVAPAY.CL  ")

    assert colaborador is not None
    assert colaborador["email"] == CORREO_VALIDO


def test_correo_desconocido_no_autentica():
    assert autenticar_colaborador("usuario.prueba@novapay.cl") is None


def test_correo_vacio_no_autentica():
    assert autenticar_colaborador("") is None
    assert autenticar_colaborador(None) is None


def test_validar_acceso_lanza_error_si_no_existe():
    with pytest.raises(ValueError):
        validar_acceso("nadie@novapay.cl")


def test_validar_acceso_devuelve_perfil_completo():
    colaborador = validar_acceso(CORREO_VALIDO)

    for campo in ("email", "nombre", "area", "cargo", "reporta_a", "fecha_ingreso"):
        assert campo in colaborador


def test_directorio_tiene_registros_suficientes():
    colaboradores = cargar_colaboradores()

    assert len(colaboradores) >= 100
    assert all(c.get("email") and c.get("area") for c in colaboradores)
