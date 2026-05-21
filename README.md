FastAPI project with async SQLAlchemy, Alembic and Docker

Start the server without Docker
Create a virtual environment and activate it:

$ virtualenv venv --python python3.11
$ source venv/bin/activate
Install the dependencies:

$ pip install -r requirements.txt
Start the PostgreSQL database:

$ docker compose up -d postgres
Run the migrations:

$ alembic upgrade head
Start the FastAPI server:

$ uvicorn src.main:app --reload

Run the test suite:
$ python src/test.py

Start the server with Docker
Simply just run $ docker compose up -d to start the project with Docker. You can follow the logs using $ docker compose logs -f backend command. You can stop the project with $ docker compose down.

Access the swagger docs at http://localhost:8000/docs.
