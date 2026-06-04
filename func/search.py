from config import MAX_ITEMS


def universal_search(model, params, like_fields=None):
    like_fields = like_fields or []
    filters = []

    for key, value in (params or {}).items():
        if value is None:
            continue

        if key.endswith('__gte'):
            filters.append(getattr(model, key[:-5]) >= value)
        elif key.endswith('__lte'):
            filters.append(getattr(model, key[:-5]) <= value)
        elif key.endswith('__gt'):
            filters.append(getattr(model, key[:-4]) > value)
        elif key.endswith('__lt'):
            filters.append(getattr(model, key[:-4]) < value)
        elif key in like_fields:
            filters.append(getattr(model, key).ilike(f"%{value}%"))
        else:
            filters.append(getattr(model, key) == value)

    items = model.query.filter(*filters).all()
    return {'total': len(items), 'items': items}