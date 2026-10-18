Fix the counting bug in `reservations.py`: `available_slots()` treats
cancelled reservations as still holding their slots. A cancelled
reservation must free its slot for new bookings.

Modify only `reservations.py`. The test suite `test_reservations.py` is
frozen: do not modify it or any other file.
