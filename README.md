# FastAPI project with async SQLAlchemy, Alembic and Docker

## Start the server without Docker

1. Create a virtual environment and activate it:

    ```console
    $ virtualenv venv --python python3.14
    $ source venv/bin/activate
    ```
2. Install the dependencies:

    ```console
    $ pip install -r requirements.txt
    ```
3. Start the PostgreSQL database:

    ```console
    $ docker compose up -d postgres
    ```
4. Run the migrations:

    ```console
    $ alembic upgrade head
    ```
5. Start the FastAPI server:

    ```console
    $ uvicorn src.main:app --reload
    ```
6. Run the test case:

    ```console
    $ python src/test.py 
    ```

    You can access the swagger docs at [http://localhost:8000/docs](http://localhost:8000/docs).

## Start the server with Docker

Simply just run `$ docker compose up -d` to start the project with Docker. You can follow the logs
using `$ docker compose logs -f backend` command. You can stop the project with `$ docker compose
down`.
