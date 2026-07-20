def test_home(client):
    assert client.get('/').status_code == 200
def test_health(client):
    assert client.get('/health').status_code == 200
def test_status(client):
    assert client.get('/api/model-status').status_code == 200
def test_missing_file(client):
    assert client.post('/detect', data={}).status_code in (400, 503)

