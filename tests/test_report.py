def test_room_inventory_report(client, seed):
    resp = client.get(f'/room_inventory_report/{seed["location"]}')
    assert resp.status_code == 200
    rows = resp.get_json()
    assert len(rows) == 1
    row = rows[0]
    assert row['location_id'] == seed['location']
    assert row['shelving_unit_id'] == seed['shelving_unit']
    assert row['shelf_id'] == seed['shelf']
    assert row['container_id'] == seed['container']
    assert row['compartment_id'] == seed['compartment']
    assert row['part_id'] == seed['part']


def test_room_inventory_report_empty_location(client, seed):
    loc = client.post('/locations', json={
        'name': 'empty-room', 'description': 'x', 'floor_number': 2,
    }).get_json()['id']
    assert client.get(f'/room_inventory_report/{loc}').get_json() == []


def test_room_inventory_report_not_found(client):
    assert client.get('/room_inventory_report/999999').status_code == 404
