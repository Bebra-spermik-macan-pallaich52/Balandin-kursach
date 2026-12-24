def test_invalid_names(client, admin, invalid_names):
    """TC_API_59. Отказ при недопустимых символах в ФИО."""
    response = client.post("/api/v1/employees", headers=admin, json=invalid_names)
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "last_name"]
    assert response.json()["detail"][1]["loc"] == ["body", "first_name"]
    assert response.json()["detail"][2]["loc"] == ["body", "middle_name"]


def test_invalid_contacts(client, admin, employee, invalid_contacts):
    """TC_API_60. Отказ при ошибках в почте и телефоне."""
    response = client.put(
        f"/api/v2/employees/{employee['id']}", headers=admin, json=invalid_contacts
    )
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "email"]
    assert response.json()["detail"][1]["loc"] == ["body", "phone"]


def test_invalid_position(client, admin, employee, invalid_position):
    """TC_API_61. Отказ при вводе должности из одних цифр."""
    response = client.patch(
        f"/api/v1/employees/{employee['id']}", headers=admin, json=invalid_position
    )
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "position"]
