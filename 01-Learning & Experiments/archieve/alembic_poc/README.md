# alembic_poc

# A. Python Environment Management with uv

This guide outlines the workflow for creating, activating, and managing Python virtual environments using **uv**, an extremely fast Python package installer and resolver.

---

## 1. Create a Virtual Environment

To create a virtual environment in your current project directory (defaults to a folder named `.venv`):

```bash
uv venv

```

### Specifying a Python Version

```bash
uv venv --python 3.12
```

## 2. Activate the Environment

### Windows (DOS)

```bash
.venv\Scripts\activate
```

### Windows (PowerShell)

```bash
.venv\Scripts\Activate.ps1
```

## 3. Install Packages from requirements.txt

```bash
uv pip install -r requirements.txt
```
# B. 🔁 Alembic Setup

Initialize Alembic:

```bash
alembic init alembic
```

This creates:
```bash
alembic/
alembic.ini
```

# C. ✏️ Configure Alembic

Edit:

📁 alembic/env.py

Find:
```Python
target_metadata = None
```

Replace with:
```Python
from models import Base
target_metadata = Base.metadata
```

# D. 🚀 Generate Migration
``` bash
alembic revision --autogenerate -m "create users table in alembic_poc schema"
```

# E. Run migration
```bash 
alembic upgrade head
```

