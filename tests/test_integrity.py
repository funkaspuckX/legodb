def test_delete_part_type_cascades_parts(client, seed):
    part_type = client.post('/part_types', json={
        'name': 'cascade-type', 'description': 'x'}).get_json()
    part = client.post('/parts', json={
        'lego_item_number': 'CASC-1', 'name': 'cascade part', 'description': 'x',
        'part_type_id': part_type['id'], 'color_id': seed['color'],
        'size_category_id': seed['size_category']}).get_json()

    assert client.delete(f'/part_types/{part_type["id"]}').get_json() is True
    assert client.get(f'/parts/{part["id"]}').status_code == 404


def test_compartment_rejects_unknown_part(client, seed):
    resp = client.post('/compartments', json={
        'container_id': seed['container'], 'compartment_number': 3,
        'part_id': 999999, 'quantity': 1, 'percentage_full': 1.0})
    assert resp.status_code == 500
