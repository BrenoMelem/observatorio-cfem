from scripts.sondas.populacao_siconfi_ibge import comparar


def test_comparar_calcula_diferenca_e_resumo_por_ano():
    siconfi = {("1500107", 2024): 110, ("1500131", 2024): 100, ("1500206", 2024): 50}
    ibge = {("1500107", 2024): 100, ("1500131", 2024): 100, ("1500305", 2024): 70}

    resultado = comparar(siconfi, ibge)

    assert [linha["diferenca_pct"] for linha in resultado["linhas"]] == [10.0, 0.0]
    assert resultado["resumo_por_ano"]["2024"] == {
        "municipios": 2, "iguais": 1, "ate_1pct": 1, "mediana_abs_pct": 5.0, "max_abs_pct": 10.0,
    }
    assert resultado["so_siconfi"] == ["1500206/2024"]
    assert resultado["so_ibge"] == ["1500305/2024"]


def test_comparar_com_defasagem_usa_a_estimativa_do_ano_anterior():
    siconfi = {("1500107", 2021): 100}
    ibge = {("1500107", 2020): 100, ("1500107", 2021): 105}

    resultado = comparar(siconfi, ibge, defasagem=1)

    assert resultado["resumo_por_ano"]["2021"]["iguais"] == 1
