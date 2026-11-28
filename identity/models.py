from corsheaders import defaults
from django.db import models
from django.contrib.auth.models import BaseUserManager,PermissionsMixin,AbstractBaseUser


class CustomBaseUserManager(BaseUserManager):
    def create_user(self,email,username,password,**kwargs):
        if not email:
            raise ValueError("email is not there")
        email= self.normalize_email(email)
        user = self.model(email=email,username=username,**kwargs)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self,email,username,password,**kwargs):
        kwargs.setdefault("is_staff",True)
        kwargs.setdefault("is_superuser",True)
        return self.create_user(email,username,password,**kwargs)

class CustomUser(AbstractBaseUser,PermissionsMixin):
    username = models.CharField(max_length=150)
    first_name = models.CharField(max_length=50)
    Surname = models.CharField(max_length=50)
    email = models.CharField(max_length=250, unique=True)
    date_joined = models.DateField(auto_now_add=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects=CustomBaseUserManager()
    USERNAME_FIELD='email'
    REQUIRED_FIELDS=['first_name','Surname','username']

    def __str__(self):
        return self.username
