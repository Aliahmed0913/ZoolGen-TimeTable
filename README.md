# ZoolGen TimeTable

ZoolGen TimeTable is a Django-based university timetable generator.

The system stores academic data in the admin panel, then generates lecture and lab schedules automatically based on the current model relationships, room types, room capacities, instructor assignments, departments, years, and available time slots.

## What The Project Does

This project helps a university build a weekly timetable with less manual work.

It supports:
- departments
- courses
- instructors
- levels and sections
- lecture halls and laboratories
- days and time slots
- automatic schedule generation from the Django admin panel

The project is designed around a simple scheduling workflow:
1. The admin enters the academic data.
2. The generator creates lecture and lab schedule rows.
3. The solver assigns rooms, time slots, and instructors.
4. The final schedule appears in the admin panel and can also be returned from the API.

## Main Features

- Generate the full schedule from the admin panel with one button
- Rebuild the schedule from scratch when needed
- Separate handling for lectures and labs
- Lecture rooms must be lecture halls
- Lab rooms must be laboratories
- Sections can be combined for labs when capacity allows
- Lecture sessions prefer earlier time slots
- Teachers are assigned from the course instructors
- Schedule API with filters for instructor, day, and level

## Project Structure

Important files:

- [`zoolgen/models.py`](c:/Users/Aliah/Coding/Django/ZoolGen_TimeTable/zoolgen/models.py)
  Stores the main data models.
- [`zoolgen/solvers/schedules.py`](c:/Users/Aliah/Coding/Django/ZoolGen_TimeTable/zoolgen/solvers/schedules.py)
  Contains the schedule generation and assignment logic.
- [`zoolgen/admin.py`](c:/Users/Aliah/Coding/Django/ZoolGen_TimeTable/zoolgen/admin.py)
  Registers models and adds the generate-schedule admin page.
- [`zoolgen/views.py`](c:/Users/Aliah/Coding/Django/ZoolGen_TimeTable/zoolgen/views.py)
  Contains the DRF endpoints.
- [`zoolgen/serializers.py`](c:/Users/Aliah/Coding/Django/ZoolGen_TimeTable/zoolgen/serializers.py)
  Serializes schedule responses for the API.

## Current Data Model

### `Department`

Used to group courses and levels.

### `Instructor`

Stores teacher title and full name.

### `Course`

Stores:
- course name
- course code
- department
- optional year
- lecture sessions per week
- lab sessions per week
- many-to-many instructors

### `Level`

Represents a student section, for example:
- Year 2 - A
- Year 2 - B

Stores:
- year
- section
- number of students
- department

### `Room`

Stores:
- room name
- floor
- capacity
- room type

Room types:
- `Lecture Hall`
- `Laboratory`

### `Day`

Represents a day in the teaching week.

### `TimeSlot`

Represents one usable time range inside one day.

### `Schedule`

Stores the final generated rows:
- session type
- course
- levels
- room
- time slot
- instructors

## How The Generator Works

The main function is:

- [`generate_schedule`](c:/Users/Aliah/Coding/Django/ZoolGen_TimeTable/zoolgen/solvers/schedules.py#L20)

It works in two phases.

### Phase 1: Create Schedule Shells

The solver first creates empty schedule rows.

- Lectures:
  One lecture row is created per course session, and all sections in the same department and year are attached to that lecture.

- Labs:
  Lab rows are created section by section, or section pairs are combined when a lab room can handle the combined capacity.

### Phase 2: Assign Resources

After the rows are created, the solver assigns:
- time slot
- room
- instructor

It respects these simple rules:
- no room can be used twice in the same time slot
- no level can be used twice in the same time slot
- no instructor can be used twice in the same time slot
- lectures use lecture halls
- labs use laboratories
- the room capacity must fit the number of students
- lectures prefer earlier time slots

## Important Refinements Already Added

These were added to make the system more stable and ready to demo:

- Levels are grouped by `department + year`, not by year only
  This prevents sections from different departments being merged by mistake.

- Courses are filtered by both department and year when schedules are created
  This keeps the correct courses inside the correct academic group.

- The admin panel has a real generate button
  You do not need to call the generator manually from code.

- Error handling was added in the admin generator view
  If something fails, the admin should show an error message instead of silently doing nothing.

- The schedule admin page now shows levels and instructors in the list
  This makes review and screenshots much easier.

## How To Use The System

### 1. Prepare the data in the admin panel

Create data in this order:

1. Departments
2. Instructors
3. Rooms
4. Days
5. Time slots
6. Levels
7. Courses

When entering data:
- set the department on each level
- set the department on each course
- set the optional year on courses if the course belongs to a specific year
- assign instructors to each course
- make sure rooms have the correct room type

### 2. Generate the schedule

In the admin panel:

1. Open `Schedules`
2. Click `Generate Schedule`
3. Optional: check `rebuild` if you want to delete old schedule rows first
4. Submit

### 3. Review the result

After generation:
- check the Schedule admin page
- use the filters for day, room type, session type, and department
- review attached levels and instructors in each row

## API Endpoints

### Generate the schedule

`POST /api/schedules/generate/`

Example body:

```json
{
  "rebuild": true
}
```

### Get schedules with filters

`GET /api/schedules/`

Supported query parameters:
- `instructor`
- `day`
- `level`

Examples:

```text
/api/schedules/?instructor=1
/api/schedules/?day=2
/api/schedules/?level=3
/api/schedules/?instructor=1&day=2&level=3
```

## Local Setup

### Install dependencies

Use your project virtual environment, then install requirements.

If you are using the same environment as this project:

```powershell
C:\Users\Aliah\Envs\ZoolGen\Scripts\python.exe -m pip install -r requirements.txt
```

If you do not use a requirements file yet, install at least:

```powershell
python -m pip install django django-environ djangorestframework psycopg2-binary
```

### Configure environment

The project reads the database from `.env`.

Current format:

```env
DATABASE_URL=postgresql://USER:PASSWORD@HOST:PORT/DB_NAME
```

### Run checks

```powershell
C:\Users\Aliah\Envs\ZoolGen\Scripts\python.exe manage.py check
```

### Run the server

```powershell
C:\Users\Aliah\Envs\ZoolGen\Scripts\python.exe manage.py runserver
```

### Open the admin

```text
http://127.0.0.1:8000/admin/
```

## Demo Flow For GitHub Or LinkedIn

Use this flow when recording screenshots or a short demo video:

1. Show the models in the admin panel:
   departments, courses, levels, rooms, time slots, instructors
2. Open the Schedule admin page
3. Click `Generate Schedule`
4. Show the success message
5. Show the final generated rows with levels and instructors
6. Show one API call:
   `/api/schedules/?instructor=1`

Good short project description:

> Built a Django university timetable generator that creates lecture and lab schedules automatically from academic data, room capacities, departments, levels, instructors, and time slots.

## Current Limitations

This version is intentionally simple and practical.

Known limitations:
- it uses a greedy assignment approach, not a full optimization engine
- it does not yet produce advanced conflict reports
- it does not yet expose a full frontend timetable board
- it assumes the entered data is valid and sufficiently complete

## Verification Done

The project was checked in the real virtual environment used by the project.

Verified:
- Django system check passes
- schedule generation works with current data
- rebuild mode works

Example successful generation result:

```text
{'created': 35, 'lecture_assigned': 5, 'lab_assigned': 30}
```

## Next Improvement Ideas

- export schedules as PDF or Excel
- add a timetable board UI
- add conflict diagnostics for unassigned rows
- add tests for generator behavior
- improve teacher assignment rules for multi-instructor labs

