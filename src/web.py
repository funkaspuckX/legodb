# Server-rendered web UI for browsing and managing inventory
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from .models import (
    db, PartType, Color, SizeCategory, Part, Location,
    ShelvingUnit, Shelf, Container, Compartment,
)

bp = Blueprint('web', __name__, url_prefix='/ui')


@bp.app_context_processor
def inject_helpers():
    return {
        'display_value': _display_value,
        'resources': RESOURCES,
        'nav': NAV_ORDER,
    }


def _field(label, type='text', required=True, model=None, label_fn=None):
    return {'label': label, 'type': type, 'required': required,
            'model': model, 'label_fn': label_fn}


def _label_name(obj):
    return obj.name


def _label_unit(obj):
    return obj.description or f'Unit #{obj.id}'


def _label_shelf(obj):
    return f'Shelf {obj.shelf_number}'


def _label_container(obj):
    return obj.description or f'Container #{obj.id}'


def _label_compartment(obj):
    return f'Compartment {obj.compartment_number}'


# Registry of browsable/editable entities. Field types: text, int, float, bool, fk.
RESOURCES = {
    'part_types': {
        'model': PartType, 'title': 'Part Types', 'singular': 'Part Type',
        'fields': {
            'name': _field('Name'),
            'description': _field('Description', required=False),
        },
    },
    'colors': {
        'model': Color, 'title': 'Colors', 'singular': 'Color',
        'fields': {
            'name': _field('Name'),
            'hex_value': _field('Hex Value'),
        },
    },
    'size_categories': {
        'model': SizeCategory, 'title': 'Size Categories', 'singular': 'Size Category',
        'fields': {
            'name': _field('Name'),
            'description': _field('Description', required=False),
        },
    },
    'parts': {
        'model': Part, 'title': 'Parts', 'singular': 'Part',
        'fields': {
            'lego_item_number': _field('LEGO Item Number'),
            'name': _field('Name'),
            'description': _field('Description', required=False),
            'part_type_id': _field('Part Type', type='fk', model=PartType),
            'color_id': _field('Color', type='fk', model=Color),
            'size_category_id': _field('Size Category', type='fk', model=SizeCategory),
        },
    },
    'locations': {
        'model': Location, 'title': 'Locations', 'singular': 'Location',
        'fields': {
            'name': _field('Name'),
            'description': _field('Description', required=False),
            'floor_number': _field('Floor Number', type='int'),
        },
    },
    'shelving_units': {
        'model': ShelvingUnit, 'title': 'Shelving Units', 'singular': 'Shelving Unit',
        'fields': {
            'description': _field('Description', required=False),
            'location_id': _field('Location', type='fk', model=Location),
            'number_of_shelves': _field('Number of Shelves', type='int'),
            'adjustable_shelves': _field('Adjustable Shelves', type='bool'),
        },
    },
    'shelves': {
        'model': Shelf, 'title': 'Shelves', 'singular': 'Shelf',
        'fields': {
            'shelving_unit_id': _field('Shelving Unit', type='fk', model=ShelvingUnit, label_fn=_label_unit),
            'shelf_number': _field('Shelf Number', type='int'),
        },
    },
    'containers': {
        'model': Container, 'title': 'Containers', 'singular': 'Container',
        'fields': {
            'description': _field('Description', required=False),
            'shelf_id': _field('Shelf', type='fk', model=Shelf, label_fn=_label_shelf),
            'percentage_full': _field('Percentage Full', type='float'),
            'number_of_compartments': _field('Number of Compartments', type='int'),
        },
    },
    'compartments': {
        'model': Compartment, 'title': 'Compartments', 'singular': 'Compartment',
        'fields': {
            'container_id': _field('Container', type='fk', model=Container, label_fn=_label_container),
            'compartment_number': _field('Compartment Number', type='int'),
            'part_id': _field('Part', type='fk', model=Part),
            'quantity': _field('Quantity', type='int', required=False),
            'percentage_full': _field('Percentage Full', type='float'),
        },
    },
}

# Human-friendly ordering of nav links
NAV_ORDER = list(RESOURCES.keys())


def _resource(name):
    resource = RESOURCES.get(name)
    if resource is None:
        abort(404)
    return resource


def _display_value(obj, field_name, spec):
    value = getattr(obj, field_name)
    if spec['type'] == 'bool':
        return 'Yes' if value else 'No'
    if spec['type'] == 'fk':
        related = spec['model'].query.get(value)
        if related is None:
            return f'#{value}'
        label_fn = spec['label_fn'] or _label_name
        return label_fn(related)
    if spec['type'] == 'float':
        return f'{value:g}'
    return value if value is not None else ''


def _coerce(form, name, spec):
    raw = form.get(name, '').strip()
    if spec['type'] == 'bool':
        return raw in ('on', 'true', '1', 'yes')
    if raw == '':
        if spec['required']:
            raise ValueError(f'{spec["label"]} is required')
        return None
    if spec['type'] == 'int':
        return int(raw)
    if spec['type'] == 'float':
        return float(raw)
    return raw


def _apply_form(obj, form, fields):
    for name, spec in fields.items():
        setattr(obj, name, _coerce(form, name, spec))


@bp.route('/')
def index():
    counts = {name: r['model'].query.count() for name, r in RESOURCES.items()}
    return render_template('index.html', resources=RESOURCES, nav=NAV_ORDER, counts=counts)


@bp.route('/<resource_name>')
def list_(resource_name):
    resource = _resource(resource_name)
    items = resource['model'].query.order_by(resource['model'].id).all()
    return render_template(
        'list.html', resource=resource, items=items,
        resource_name=resource_name, nav=NAV_ORDER,
    )


@bp.route('/<resource_name>/new', methods=['GET', 'POST'])
def create(resource_name):
    resource = _resource(resource_name)
    fields = resource['fields']
    if request.method == 'POST':
        try:
            values = {name: _coerce(request.form, name, spec) for name, spec in fields.items()}
        except (ValueError, TypeError) as e:
            flash(str(e), 'error')
            return render_template(
                'form.html', resource=resource, resource_name=resource_name,
                nav=NAV_ORDER, item=None, fields=fields,
                fk_options=_fk_options(fields), error=str(e),
                form_values=request.form,
            )
        obj = resource['model'](**values)
        db.session.add(obj)
        db.session.commit()
        flash(f'{resource["singular"]} created.', 'success')
        return redirect(url_for('web.list_', resource_name=resource_name))
    return render_template(
        'form.html', resource=resource, resource_name=resource_name,
        nav=NAV_ORDER, item=None, fields=fields,
        fk_options=_fk_options(fields), error=None, form_values={},
    )


@bp.route('/<resource_name>/<int:item_id>/edit', methods=['GET', 'POST'])
def edit(resource_name, item_id):
    resource = _resource(resource_name)
    obj = resource['model'].query.get_or_404(item_id)
    fields = resource['fields']
    if request.method == 'POST':
        try:
            _apply_form(obj, request.form, fields)
        except (ValueError, TypeError) as e:
            flash(str(e), 'error')
            return render_template(
                'form.html', resource=resource, resource_name=resource_name,
                nav=NAV_ORDER, item=obj, fields=fields,
                fk_options=_fk_options(fields), error=str(e),
                form_values=request.form,
            )
        db.session.commit()
        flash(f'{resource["singular"]} updated.', 'success')
        return redirect(url_for('web.list_', resource_name=resource_name))
    return render_template(
        'form.html', resource=resource, resource_name=resource_name,
        nav=NAV_ORDER, item=obj, fields=fields,
        fk_options=_fk_options(fields), error=None, form_values={},
    )


@bp.route('/<resource_name>/<int:item_id>/delete', methods=['POST'])
def delete(resource_name, item_id):
    resource = _resource(resource_name)
    obj = resource['model'].query.get_or_404(item_id)
    db.session.delete(obj)
    db.session.commit()
    flash(f'{resource["singular"]} deleted.', 'success')
    return redirect(url_for('web.list_', resource_name=resource_name))


def _fk_options(fields):
    options = {}
    for name, spec in fields.items():
        if spec['type'] == 'fk':
            label_fn = spec['label_fn'] or _label_name
            options[name] = [
                (obj.id, label_fn(obj))
                for obj in spec['model'].query.order_by(spec['model'].id).all()
            ]
    return options
