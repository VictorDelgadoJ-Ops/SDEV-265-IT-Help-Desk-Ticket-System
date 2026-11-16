if __package__:
    from .app import create_app
else:
    from app import create_app


app = create_app()


if __name__ == "__main__":
    app.run()
