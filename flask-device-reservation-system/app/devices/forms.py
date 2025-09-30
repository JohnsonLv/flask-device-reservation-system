from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length

class DeviceForm(FlaskForm):
    name = StringField('Device Name',
                      validators=[DataRequired(), Length(min=2, max=100)])
    model = StringField('Model',
                       validators=[DataRequired(), Length(min=2, max=100)])
    status = SelectField('Status',
                        choices=[('available', 'Available'), 
                                 ('maintenance', 'In Maintenance'), 
                                 ('reserved', 'Reserved')],
                        validators=[DataRequired()])
    location = StringField('Location',
                          validators=[DataRequired(), Length(min=2, max=100)])
    category = StringField('Category',
                          validators=[DataRequired(), Length(min=2, max=50)])
    description = TextAreaField('Description')
    submit = SubmitField('Save')
