import sqlite3

import pytest
from sqlalchemy import event
from sqlalchemy.engine import Engine

from src import create_app
from src.models import db


@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection, _):
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


@pytest.fixture
def app(tmp_path):
    app = create_app(test_config={
        'TESTING': True,
        'PROPAGATE_EXCEPTIONS': False,
        'SQLALCHEMY_DATABASE_URI': f'sqlite:///{tmp_path}/test.db',
        'SQLALCHEMY_TRACK_MODIFICATIONS': False,
        'SQLALCHEMY_ECHO': False,
    })
    with app.app_context():
        db.create_all()
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def seed(client):
    ids = {}
    ids['part_type'] = client.post('/part_types', json={
        'name': 'seed-type', 'description': 'seed'}).get_json()['id']
    ids['color'] = client.post('/colors', json={
        'name': 'seed-red', 'hex_value': '#FF0000'}).get_json()['id']
    ids['size_category'] = client.post('/size_categories', json={
        'name': 'seed-small', 'description': 'seed'}).get_json()['id']
    ids['part'] = client.post('/parts', json={
        'lego_item_number': 'SEED-1', 'name': 'seed part', 'description': 'seed',
        'part_type_id': ids['part_type'], 'color_id': ids['color'],
        'size_category_id': ids['size_category']}).get_json()['id']
    ids['location'] = client.post('/locations', json={
        'name': 'seed-room', 'description': 'seed', 'floor_number': 1}).get_json()['id']
    ids['shelving_unit'] = client.post('/shelving_units', json={
        'description': 'seed unit', 'location_id': ids['location'],
        'number_of_shelves': 4, 'adjustable_shelves': False}).get_json()['id']
    ids['shelf'] = client.post('/shelves', json={
        'shelving_unit_id': ids['shelving_unit'], 'shelf_number': 1}).get_json()['id']
    ids['container'] = client.post('/containers', json={
        'description': 'seed box', 'shelf_id': ids['shelf'],
        'percentage_full': 50.0, 'number_of_compartments': 2}).get_json()['id']
    ids['compartment'] = client.post('/compartments', json={
        'container_id': ids['container'], 'compartment_number': 1,
        'part_id': ids['part'], 'quantity': 10, 'percentage_full': 25.0}).get_json()['id']
    return ids
