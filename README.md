# IP_Management
IP Management of the University
This is a university IP Portfolio project built using HTML, CSS, Javascript. Follow the instructions below to set up and run the project.


## Prerequisites

- Python 3.x
- pip (Python package manager)


## Setup Instructions

1. **Create a Python virtual environment**  

```bash
python -m venv env

```

2. **Activate the environment**

- Windows:

```bash
env\Scripts\activate
```

- Linux / macOS:
```bash
source env/bin/activate
```

3. **Set up the database**

- Create a folder named "db" in the project directory.

- Copy your existing database file(s) into the db folder.

4. **Install dependencies**

```bash
pip install -r requirements.txt
```

5. **Run the application**

```bash
python backend/app.py
```

## Project Structure

```bash
IP_Portfolio/
│
├─ db/                 # Folder containing your database file(s)
├─ env/                 # Python virtual environment
├─ backend/              # All the backend files
├─ frontend/             # All the frontend files
├─ requirements.txt    # Python dependencies
└─ README.md           # Project documentation
```

## Notes

Always activate your virtual environment before running the app.

Ensure that your database file is correctly placed inside the db folder.

