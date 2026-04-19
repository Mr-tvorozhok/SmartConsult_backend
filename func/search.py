from config import MAX_ITEMS

def universal_search(model, params, like_fields=None, page=1, per_page=MAX_ITEMS):
    if like_fields is None:
        like_fields = []

    query = model.query

    for field, value in params.items():
        if value in [None, ""]:
            continue

        if not hasattr(model, field):
            continue

        column = getattr(model, field)

        if field in like_fields:
            query = query.filter(column.ilike(f"%{value}%"))
        else:
            query = query.filter(column == value)

    total = query.count()

    items = query.offset((page - 1) * per_page).limit(per_page).all()

    return {
        "items": items,
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": (total + per_page - 1) // per_page
    }