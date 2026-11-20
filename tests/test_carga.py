"""Pruebas unitarias e integradas de carga de CSV."""

from pathlib import Path

import pandas as pd
import pytest

from ventas.carga import CargadorDatos
from ventas.limpieza import COLUMNAS_OBLIGATORIAS


def test_cargador_solo_guarda_ruta_sin_copias_ocultas(tmp_path: Path) -> None:
    ruta = tmp_path / "ventas.csv"
    ruta.write_text(
        "fecha,producto,categoría,cantidad,precio,costo\n2026-01-10,Mouse,Tecnología,2,25.5,15.0\n",
        encoding="utf-8",
    )

    cargador = CargadorDatos(ruta)
    assert cargador.ruta == ruta
    assert vars(cargador) == {"ruta": ruta}

    _ = cargador.cargar()
    assert vars(cargador) == {"ruta": ruta}


def test_cargador_admite_bom_y_recorta_espacios_encabezados(tmp_path: Path) -> None:
    ruta = tmp_path / "bom.csv"
    contenido = (
        " fecha , producto , categoría , cantidad , precio , costo \n"
        "2026-01-10,Cuaderno,Papelería,2,10.0,6.0\n"
    )
    ruta.write_bytes(b"\xef\xbb\xbf" + contenido.encode("utf-8"))

    df = CargadorDatos(ruta).cargar()
    assert list(df.columns) == list(COLUMNAS_OBLIGATORIAS)
    assert len(df) == 1


def test_cargador_informa_y_excluye_columnas_adicionales(tmp_path: Path) -> None:
    ruta = tmp_path / "extra.csv"
    ruta.write_text(
        "fecha,producto,categoría,cantidad,precio,costo,vendedor,sucursal\n"
        "2026-01-10,Cuaderno,Papelería,2,10.0,6.0,Ana,Centro\n",
        encoding="utf-8",
    )

    with pytest.warns(UserWarning, match="vendedor.*sucursal"):
        df = CargadorDatos(ruta).cargar()

    assert list(df.columns) == list(COLUMNAS_OBLIGATORIAS)


def test_cargador_archivo_inexistente_lanza_file_not_found(tmp_path: Path) -> None:
    ruta = tmp_path / "no_existe.csv"
    with pytest.raises(FileNotFoundError, match="no_existe.csv"):
        CargadorDatos(ruta).cargar()


@pytest.mark.parametrize(
    "contenido",
    [
        "",
        "   \n  \t  \n",
        "fecha,producto,categoría,cantidad,precio,costo\n",
    ],
)
def test_cargador_archivo_vacio_o_solo_encabezados_lanza_value_error(
    tmp_path: Path, contenido: str
) -> None:
    ruta = tmp_path / "vacio.csv"
    ruta.write_text(contenido, encoding="utf-8")

    with pytest.raises(ValueError, match="registros|vacío"):
        CargadorDatos(ruta).cargar()


def test_cargador_exige_tilde_en_categoria_y_columnas_obligatorias(tmp_path: Path) -> None:
    ruta = tmp_path / "sin_tilde.csv"
    ruta.write_text(
        "fecha,producto,categoria,cantidad,precio,costo\n2026-01-10,Mouse,Tec,1,10,5\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="categoría"):
        CargadorDatos(ruta).cargar()


def test_cargador_detecta_encabezados_repetidos(tmp_path: Path) -> None:
    ruta = tmp_path / "repetidos.csv"
    ruta.write_text(
        "fecha,producto,categoría,cantidad,precio, precio ,costo\n"
        "2026-01-10,Mouse,Tecnología,1,10,12,5\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="precio"):
        CargadorDatos(ruta).cargar()


def test_cargador_codificacion_incompatible_y_csv_mal_formado_encadenan_causa(
    tmp_path: Path,
) -> None:
    ruta_enc = tmp_path / "latin1.csv"
    ruta_enc.write_bytes("fecha,producto,categoría,cantidad,precio,costo\n2026-01-10,Café,Bebidas,1,5,2\n".encode("latin-1"))

    with pytest.raises(ValueError) as exc_enc:
        CargadorDatos(ruta_enc).cargar()
    assert exc_enc.value.__cause__ is not None

    ruta_mal = tmp_path / "mal.csv"
    ruta_mal.write_text(
        'fecha,producto,categoría,cantidad,precio,costo\n2026-01-10,"Mouse sin cierre,Tec,1,10,5\n',
        encoding="utf-8",
    )
    with pytest.raises(ValueError) as exc_mal:
        CargadorDatos(ruta_mal).cargar()
    assert exc_mal.value.__cause__ is not None


def test_cargador_permission_error_se_propaga(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ruta = tmp_path / "protegido.csv"
    ruta.write_text("fecha,producto,categoría,cantidad,precio,costo\n2026-01-10,A,B,1,2,1\n", encoding="utf-8")

    def abrir_denegado(*args: object, **kwargs: object) -> object:
        raise PermissionError("Acceso denegado")

    monkeypatch.setattr(Path, "open", abrir_denegado)
    with pytest.raises(PermissionError):
        CargadorDatos(ruta).cargar()


def test_cargar_y_limpiar_integra_limpieza(tmp_path: Path) -> None:
    ruta = tmp_path / "mixto.csv"
    ruta.write_text(
        "fecha,producto,categoría,cantidad,precio,costo\n"
        "2026-01-10, Cuaderno ,Papelería,2,10.0,6.0\n"
        "2026-02-30,Lapicero,Papelería,0,-5,1\n",
        encoding="utf-8",
    )

    limpios, incidencias = CargadorDatos(ruta).cargar_y_limpiar()
    assert isinstance(limpios, pd.DataFrame)
    assert len(limpios) == 1
    assert limpios.loc[0, "producto"] == "Cuaderno"
    assert len(incidencias[incidencias["accion"] == "Fila descartada"]) == 3
