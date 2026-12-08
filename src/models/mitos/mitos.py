import mongoengine as me
from src.config import MONGO_MITOS_DB

# class OrganizationOwner(me.EmbeddedDocument):
#     id = me.StringField()
#     name = me.StringField()

class Mitos(me.Document):
  meta = {"collection": "services", "db_alias": MONGO_MITOS_DB}

  # org_owner = me.EmbeddedDocumentField(OrganizationOwner)
  # provision_org_owner_directory = me.EmbeddedDocumentField(OrganizationOwner), 
  # service_id = me.StringField(),
  # description = me.StringField(),
  # official_title = me.StringField(),
  # alternative_titles = me.ListField(me.StringField()),
  # application_type = me.StringField(),
  # application_submission_type = me.ListField(me.StringField()),
  # status = me.BooleanField()
  metadata = me.DictField()
  service_id = me.StringField()
  sync_status = me.StringField()
  last_updated = me.DateTimeField()
  uuid = me.StringField()
  title = me.StringField()
  ns = me.StringField()
  index = me.IntField()
  first_seen_at = me.DateTimeField()
  last_seen_at = me.DateTimeField()
  last_run_id = me.StringField()
  url = me.StringField()
  content_hash = me.StringField()

  def to_dict(self):
    return self.to_mongo().to_dict()

    