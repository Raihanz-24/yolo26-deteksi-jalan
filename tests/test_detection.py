def test_invalid_source(client):
    response = client.post('/detect', data={'source_type':'bad','confidence':'0.2'})
    assert response.status_code in (400, 503)

