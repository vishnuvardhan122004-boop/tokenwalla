from django.apps import AppConfig


class ScansConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'scans'

    def ready(self):
        from tokenwalla.file_cleanup import connect_file_cleanup
        connect_file_cleanup(self.get_model('Scan'), 'image')
