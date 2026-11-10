"""Delete a model's old image files from storage when they are replaced or the row goes (ROADMAP 68).

Without this every replaced or deleted doctor photo, doctor banner and scan photo
stays in Cloudinary forever. Hospital banner/logo/gallery do it by hand in
hospitals/views.py; this covers the rows that are saved through DRF ViewSets,
`destroy`, `force_delete` and `bulk_delete`, whatever path they take.

Deletion runs on commit, so a save or delete that rolls back never loses the
photo, and a storage failure is logged, never raised: it must not fail a save.
"""
import logging

from django.apps import apps
from django.db import models, transaction
from django.db.models.signals import post_delete, post_save, pre_save

logger = logging.getLogger('tokenwalla')


def _still_referenced(name):
    """True when ANY file field in the project still points at this name."""
    for model in apps.get_models():
        for field in model._meta.get_fields():
            if isinstance(field, models.FileField) and model._default_manager.filter(**{field.name: name}).exists():
                return True
    return False


def _delete_on_commit(field, name):
    def _run():
        try:
            if not _still_referenced(name):
                field.storage.delete(name)
        except Exception:
            logger.exception('file_cleanup: could not delete %s', name)
    transaction.on_commit(_run)


def connect_file_cleanup(model, *field_names):
    fields = [model._meta.get_field(n) for n in field_names]

    def remember(sender, instance, **kwargs):
        row = (model._default_manager.filter(pk=instance.pk).values(*field_names).first()
               if instance.pk else None)
        instance._files_before_save = row or {}

    def after_save(sender, instance, created=False, **kwargs):
        before = getattr(instance, '_files_before_save', {})
        for field in fields:
            old = before.get(field.name)
            if old and old != (getattr(instance, field.name).name or None):
                _delete_on_commit(field, old)

    def after_delete(sender, instance, **kwargs):
        for field in fields:
            name = getattr(instance, field.name).name
            if name:
                _delete_on_commit(field, name)

    uid = f'file_cleanup_{model._meta.label_lower}'
    pre_save.connect(remember, sender=model, dispatch_uid=uid + '_pre', weak=False)
    post_save.connect(after_save, sender=model, dispatch_uid=uid + '_post', weak=False)
    post_delete.connect(after_delete, sender=model, dispatch_uid=uid + '_del', weak=False)
