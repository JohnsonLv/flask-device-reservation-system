from app import create_app, db
from app.models import User, Device, Reservation

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {'db': db, 'User': User, 'Device': Device, 'Reservation': Reservation}

if __name__ == '__main__':
    app.run(debug=True)
