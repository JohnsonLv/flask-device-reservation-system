from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, SubmitField, BooleanField, PasswordField
from wtforms.validators import DataRequired, Length, Email, Optional, EqualTo
from app.models import User

class UserForm(FlaskForm):
    username = StringField('Username',
                           validators=[DataRequired(), Length(min=4, max=20)])
    email = StringField('Email',
                        validators=[DataRequired(), Email()])
    role = SelectField('Role',
                       choices=[('admin', 'Administrator'), 
                                ('supervisor', 'Supervisor'), 
                                ('engineer', 'Engineer'), 
                                ('general', 'General User')],
                       validators=[DataRequired()])
    first_name = StringField('First Name')
    last_name = StringField('Last Name')
    is_active = BooleanField('Active', default=True)
    submit = SubmitField('Save')

class ChangePasswordForm(FlaskForm):
    current_password = PasswordField('Current Password', validators=[DataRequired()])
    new_password = PasswordField('New Password', validators=[DataRequired()])
    confirm_password = PasswordField('Confirm New Password',
                                     validators=[DataRequired(), EqualTo('new_password')])
    submit = SubmitField('Change Password')
