# Used Textbook Marketplace

Student: Sumer Menga (1009417)
Course: Introduction to Programming
Demo Video (Unlisted, <= 3 min): [https://www.youtube.com/watch?v=MmXg2VtE79Q](https://www.youtube.com/watch?v=mJl0udWgVak)

## Overview
A Flask and SQLite web app for university students to register, log in, post used textbooks for sale, filter by title, course code, or max price, edit or delete their own listings, and make offers on other listings.

## How to Run
1. Install packages:
   pip install -r requirements.txt
2. Run the app:
   flask run
   (On Windows, if needed: set FLASK_APP=app.py then flask run.)

## Features
- User registration, login, and logout with hashed passwords (Werkzeug)
- Create, edit, and delete textbook listings (owner-only edit/delete checks)
- Search and filter listings by title, course code, and maximum price
- Sorting listings by price via insertion sort (insertion_sort_listings)
- Submit offers on listings and view offer counts
- Automatic SQLite database initialization from schema.sql on startup

## Demo Video Notes
- Walkthrough covers registration, login, listing creation, filtering/sorting, offers, and SQLite persistence
