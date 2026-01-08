def test_messages(client):
    r = client.get("/messages?limit=2&offset=0")
    assert r.status_code == 200
    assert "data" in r.json()
