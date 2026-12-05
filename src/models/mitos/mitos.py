import mongoengine as me
from datetime import datetime
from src.models.timestamp import TimeStampedModel
from src.config import MONGO_MITOS_DB

class OrganizationOwner(me.EmbeddedDocument):
    id = me.StringField()
    name = me.StringField()

class Mitos(TimeStampedModel):
  meta = {"collection": "services", "db_alias": MONGO_MITOS_DB}

  org_owner = me.EmbeddedDocumentField(OrganizationOwner)
  provision_org_owner_directory = me.EmbeddedDocumentField(OrganizationOwner), 
  service_id = me.StringField(),
  description = me.StringField(),
  official_title = me.StringField(),
  alternative_titles = me.ListField(me.StringField()),
  application_type = me.StringField(),
  application_submission_type = me.ListField(me.StringField()),
  status = me.BooleanField()

  def to_dict(self):
    return self.to_mongo().to_dict()

    