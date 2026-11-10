from django.apps import AppConfig


class DoctorsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'doctors'

    def ready(self):
        from tokenwalla.file_cleanup import connect_file_cleanup
        connect_file_cleanup(self.get_model('Doctor'), 'image', 'hospital_image')
