from django.db import migrations


SQL = """
ALTER TABLE parties_location
    ADD COLUMN IF NOT EXISTS parent_id bigint NULL;

CREATE INDEX IF NOT EXISTS parties_location_parent_id_idx
    ON parties_location (parent_id);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'parties_location_parent_id_fk'
    ) THEN
        ALTER TABLE parties_location
            ADD CONSTRAINT parties_location_parent_id_fk
            FOREIGN KEY (parent_id) REFERENCES parties_location(id)
            DEFERRABLE INITIALLY DEFERRED;
    END IF;
END $$;
"""


class Migration(migrations.Migration):
    dependencies = [("parties", "0010_location_parent")]
    operations = [migrations.RunSQL(SQL, reverse_sql=migrations.RunSQL.noop)]
