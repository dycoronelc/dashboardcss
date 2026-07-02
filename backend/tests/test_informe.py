"""Pruebas API informe CSS."""


def test_informe_filter_options(client, auth_headers):
    response = client.get("/api/v1/informe/filters/options", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "executing_units" in data
    assert "modalities" in data
    assert "shifts" in data


def test_informe_productividad_summary(client, auth_headers):
    response = client.get(
        "/api/v1/informe/productividad-puntos/summary",
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert "total_studies" in data
    assert "by_month" in data
    assert "radiologists" in data


def test_informe_turnos_summary(client, auth_headers):
    response = client.get("/api/v1/informe/turnos/summary", headers=auth_headers)
    assert response.status_code == 200
    assert "by_shift" in response.json()


def test_informe_rfm_radiologists_summary(client, auth_headers):
    response = client.get("/api/v1/informe/rfm/radiologists/summary", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "radiologist_count" in data
    assert "top_radiologists" in data


def test_informe_mamas_summary(client, auth_headers):
    response = client.get("/api/v1/informe/mamas/summary", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "lunit_bands" in data
    assert "birads" in data
    assert "suspicious_birads_count" in data


def test_informe_tuberculosis_summary(client, auth_headers):
    response = client.get("/api/v1/informe/tuberculosis/summary", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "lunit_bands" in data
    assert "tb_bands" in data
    assert "high_risk_tb_count" in data


def test_active_radiologist_count_consistent_across_endpoints(client, auth_headers):
    """Capacidad, Productividad y RFM deben reportar el mismo total de radiólogos activos."""
    params = "?month_from=2026-06&month_to=2026-06"
    cap = client.get(f"/api/v1/capacity/summary{params}", headers=auth_headers)
    prod = client.get(f"/api/v1/informe/productividad-puntos/summary{params}", headers=auth_headers)
    rfm = client.get(f"/api/v1/informe/rfm/radiologists/summary{params}", headers=auth_headers)
    assert cap.status_code == 200
    assert prod.status_code == 200
    assert rfm.status_code == 200
    cap_rad = cap.json()["active_radiologist_count"]
    prod_rad = prod.json()["radiologist_count"]
    rfm_rad = rfm.json()["radiologist_count"]
    assert cap_rad == prod_rad == rfm_rad
