def test_stats(client):
    r = client.get("/stats")
    assert r.status_code == 200
    assert "total_messages" in r.json()
