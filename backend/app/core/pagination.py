def page(items, offset, size):
    return items[:size], offset + size if len(items) > size else None
