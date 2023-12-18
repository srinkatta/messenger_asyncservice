# aapoon Event Processing Service

## Overview

This project is a Django-based app developed using Python 3.11. It is designed to process events from AWS event-bridge.

## Prerequisites

Before you begin, ensure you have the following prerequisites installed:

- Python 3.11 or 3.12 (you can install it directly or use [pyenv](https://github.com/pyenv/pyenv))
- [Poetry](https://python-poetry.org/) (a dependency manager for Python)
- [Pre-commit](https://pre-commit.com/) (optional for developers)

## Getting Started

Follow these steps to set up and run the project:

1. **Clone the Repository:**

    ```bash
    git clone https://github.com/aapoondpl/messenger_asyncservice.git
    cd messenger_asyncservice
    ```

2. **Install Dependencies:**

    ```bash
    poetry install
    ```

3. **Copy Environment Variables:**

    ```bash
    cp .env.example .env
    ```

4. **Update Environment Variables:**

    Edit the `.env` file and update the values according to your configuration.

5. **Run the Development Server:**

    ```bash
    python manage.py runserver
    ```

    The application will be accessible at [http://localhost:8000/](http://localhost:8000/).
    You can view the swagger docs at [http://127.0.0.1:8000/api/events/schema/swagger-ui/](http://127.0.0.1:8000/api/events/schema/swagger-ui/)

## Developer Setup

If you're a developer contributing to this project, it is recommended to set up pre-commit hooks. Follow these steps:

1. **Install pre-commit:**

    ```bash
    pre-commit install
    ```

2. **Run Pre-commit on Every Commit:**

    With pre-commit installed, it will automatically run checks on your code every time you make a commit.
