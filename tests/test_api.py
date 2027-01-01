import uuid

import pytest


def _uniq():
    return uuid.uuid4().hex[:8]


def make_payload(resource, seed):
    u = _uniq()
    return {
        'colors': {
            'name': f'color-{u}', 'hex_value': f'#A{u[:5].upper()}',
        },
        'part_types': {
            'name': f'type-{u}', 'description': 'a part type',
        },
        'size_categories': {
            'name': f'size-{u}', 'description': 'a size category',
        },
        'locations': {
            'name': f'loc-{u}', 'description': 'a location', 'floor_number': 1,
        },
        'shelving_units': {
            'description': 'a unit', 'location_id': seed['location'],
            'number_of_shelves': 4, 'adjustable_shelves': True,
        },
        'shelves': {
            'shelving_unit_id': seed['shelving_unit'], 'shelf_number': 2,
        },
        'containers': {
            'description': 'a box', 'shelf_id': seed['shelf'],
            'percentage_full': 10.0, 'number_of_compartments': 3,
        },
        'parts': {
            'lego_item_number': f'ITEM-{u}', 'name': f'part-{u}',
            'description': 'a part', 'part_type_id': seed['part_type'],
            'color_id': seed['color'], 'size_category_id': seed['size_category'],
        },
        'compartments': {
            'container_id': seed['container'], 'compartment_number': 2,
            'part_id': seed['part'], 'quantity': 5, 'percentage_full': 10.0,
        },
    }[resource]


REQUIRED = {
    'colors': ['name', 'hex_value'],
    'part_types': ['name', 'description'],
    'size_categories': ['name', 'description'],
    'locations': ['name', 'description', 'floor_number'],
    'shelving_units': ['description', 'location_id', 'number_of_shelves', 'adjustable_shelves'],
    'shelves': ['shelving_unit_id', 'shelf_number'],
    'containers': ['description', 'shelf_id', 'percentage_full', 'number_of_compartments'],
    'parts': ['lego_item_number', 'name', 'description', 'part_type_id', 'color_id', 'size_category_id'],
    'compartments': ['container_id', 'compartment_number', 'part_id', 'quantity', 'percentage_full'],
}

UPDATES = {
    'colors': {'hex_value': '#123456'},
    'part_types': {'description': 'updated description'},
    'size_categories': {'description': 'updated description'},
    'locations': {'floor_number': 3},
    'shelving_units': {'number_of_shelves': 8},
    'shelves': {'shelf_number': 7},
    'containers': {'percentage_full': 95.0},
    'parts': {'description': 'updated description'},
    'compartments': {'quantity': 99},
}

RESOURCES = sorted(REQUIRED)


@pytest.mark.parametrize('resource', RESOURCES)
def test_create_get_index_delete(client, seed, resource):
    payload = make_payload(resource, seed)
    resp = client.post(f'/{resource}', json=payload)
    assert resp.status_code == 200
    obj = resp.get_json()
    assert obj['id']
    for key, value in payload.items():
        assert obj[key] == value

    index_ids = [o['id'] for o in client.get(f'/{resource}').get_json()]
    assert obj['id'] in index_ids
    assert client.get(f'/{resource}/{obj["id"]}').get_json() == obj

    assert client.delete(f'/{resource}/{obj["id"]}').get_json() is True
    assert client.get(f'/{resource}/{obj["id"]}').status_code == 404


@pytest.mark.parametrize('resource', RESOURCES)
def test_create_missing_required_field(client, seed, resource):
    for field in REQUIRED[resource]:
        payload = make_payload(resource, seed)
        payload.pop(field)
        resp = client.post(f'/{resource}', json=payload)
        assert resp.status_code == 400, f'{resource} missing {field}'


@pytest.mark.parametrize('resource', RESOURCES)
def test_update(client, seed, resource):
    payload = make_payload(resource, seed)
    obj = client.post(f'/{resource}', json=payload).get_json()

    update = UPDATES[resource]
    resp = client.put(f'/{resource}/{obj["id"]}', json=update)
    assert resp.status_code == 200
    updated = resp.get_json()
    for key, value in update.items():
        assert updated[key] == value
    for key, value in payload.items():
        if key not in update:
            assert updated[key] == value

    assert client.get(f'/{resource}/{obj["id"]}').get_json() == updated


@pytest.mark.parametrize('resource', RESOURCES)
def test_update_not_found(client, resource):
    assert client.put(f'/{resource}/999999', json={'x': 1}).status_code == 404


@pytest.mark.parametrize('resource', RESOURCES)
def test_delete_not_found(client, resource):
    assert client.delete(f'/{resource}/999999').status_code == 404


def test_update_empty_body(client, seed):
    obj = client.post('/part_types', json={
        'name': 'empty-body', 'description': 'x'}).get_json()
    assert client.put(f'/part_types/{obj["id"]}', json={}).status_code == 400
