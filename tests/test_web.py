import pytest


def test_index(client):
    resp = client.get('/ui/')
    assert resp.status_code == 200
    assert b'Inventory Dashboard' in resp.data


def test_list_empty(client):
    resp = client.get('/ui/parts')
    assert resp.status_code == 200
    assert b'No parts yet' in resp.data


def test_unknown_resource_404(client):
    assert client.get('/ui/bogus').status_code == 404


def test_color_crud_via_web(client, app):
    from src.models import Color

    # create
    resp = client.post('/ui/colors/new', data={
        'name': 'web-blue', 'hex_value': '#0000FF',
    })
    assert resp.status_code == 302
    resp = client.get('/ui/colors')
    assert b'web-blue' in resp.data

    # find id
    with app.app_context():
        color_id = Color.query.filter_by(name='web-blue').one().id

    # edit
    resp = client.post(f'/ui/colors/{color_id}/edit', data={
        'name': 'web-blue', 'hex_value': '#00FF00',
    })
    assert resp.status_code == 302
    with app.app_context():
        assert Color.query.get(color_id).hex_value == '#00FF00'

    # delete
    resp = client.post(f'/ui/colors/{color_id}/delete')
    assert resp.status_code == 302
    with app.app_context():
        assert Color.query.get(color_id) is None


def test_part_form_shows_fk_options(client, seed):
    resp = client.get('/ui/parts/new')
    assert resp.status_code == 200
    assert b'seed-type' in resp.data  # part type option
    assert b'seed-red' in resp.data   # color option


def test_part_create_via_web(client, seed):
    resp = client.post('/ui/parts/new', data={
        'lego_item_number': 'WEB-1', 'name': 'web part',
        'description': 'via web', 'part_type_id': seed['part_type'],
        'color_id': seed['color'], 'size_category_id': seed['size_category'],
    })
    assert resp.status_code == 302
    resp = client.get('/ui/parts')
    assert b'WEB-1' in resp.data
    assert b'seed-type' in resp.data  # fk resolved to name


def test_required_field_validation(client):
    resp = client.post('/ui/colors/new', data={
        'name': '', 'hex_value': '#123456',
    })
    assert resp.status_code == 200
    assert b'required' in resp.data
    assert b'#123456' in resp.data  # form redisplayed


def test_full_hierarchy_via_web(client):
    # create location -> unit -> shelf -> container -> compartment through the UI
    r = client.post('/ui/locations/new', data={
        'name': 'web-room', 'description': '', 'floor_number': '2'})
    assert r.status_code == 302

    r = client.post('/ui/shelving_units/new', data={
        'description': 'unit', 'location_id': '1',
        'number_of_shelves': '3', 'adjustable_shelves': 'on'})
    assert r.status_code == 302

    r = client.post('/ui/shelves/new', data={
        'shelving_unit_id': '1', 'shelf_number': '1'})
    assert r.status_code == 302

    r = client.post('/ui/containers/new', data={
        'description': 'box', 'shelf_id': '1',
        'percentage_full': '40', 'number_of_compartments': '2'})
    assert r.status_code == 302

    # seed a part to put in the compartment
    r = client.post('/ui/part_types/new', data={'name': 't', 'description': ''})
    assert r.status_code == 302
    r = client.post('/ui/colors/new', data={'name': 'c', 'hex_value': '#111111'})
    assert r.status_code == 302
    r = client.post('/ui/size_categories/new', data={'name': 's', 'description': ''})
    assert r.status_code == 302
    r = client.post('/ui/parts/new', data={
        'lego_item_number': 'P1', 'name': 'p', 'description': '',
        'part_type_id': '1', 'color_id': '1', 'size_category_id': '1'})
    assert r.status_code == 302

    r = client.post('/ui/compartments/new', data={
        'container_id': '1', 'compartment_number': '1',
        'part_id': '1', 'quantity': '5', 'percentage_full': '10'})
    assert r.status_code == 302

    resp = client.get('/ui/compartments')
    assert b'p' in resp.data
    assert resp.status_code == 200
