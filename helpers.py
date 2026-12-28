from functools import wraps
from flask import session, redirect, url_for, flash


def login_required(view_func):
    @wraps(view_func)
    def wrapped_view(**kwargs):
        if session.get("user_id") is None:
            flash("Please log in to access this page.")
            return redirect(url_for("login"))
        return view_func(**kwargs)
    return wrapped_view


def validate_listing_input(title, course_code, price_raw):
    title = (title or "").strip()
    course_code = (course_code or "").strip().upper()
    if len(title) < 2:
        return False, "Book title must be at least 2 characters long."
    if len(course_code) < 2:
        return False, "Course code is required."
    try:
        price = float(price_raw)
    except (ValueError, TypeError):
        return False, "Price must be a valid number."
    if price <= 0:
        return False, "Price must be greater than 0."
    return True, (title, course_code, price)


def insertion_sort_listings(items, key="price"):
    arr = list(items)
    for i in range(1, len(arr)):
        current = arr[i]
        j = i - 1
        while j >= 0 and arr[j][key] > current[key]:
            arr[j + 1] = arr[j]
            j -= 1
        arr[j + 1] = current
    return arr