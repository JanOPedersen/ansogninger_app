class AppController:
    def __init__(self, db, docgen, blob_utils, date_utils):
        self.db = db
        self.docgen = docgen
        self.blob_utils = blob_utils
        self.date_utils = date_utils

    # ---------------------------
    # CRUD operations
    # ---------------------------
    def load_all(self):
        return self.db.get_all()

    def load_record(self, record_id):
        return self.db.get_by_id(record_id)

    def save_record(self, record_id, data):
        if record_id is None:
            return self.db.insert(data)
        else:
            self.db.update(record_id, data)
            return record_id

    def delete_record(self, record_id):
        self.db.delete(record_id)

    # ---------------------------
    # Document generation
    # ---------------------------
    def generate_application(self, firma, addresse, postnummer, stilling):
        return self.docgen.generate_application(firma, addresse, postnummer, stilling)

    # ---------------------------
    # BLOB handling
    # ---------------------------
    def zip_files(self, paths):
        return self.blob_utils.zip_files(paths)

    def unzip_blob(self, blob, folder):
        return self.blob_utils.unzip_blob(blob, folder)

    # ---------------------------
    # Date handling
    # ---------------------------
    def parse_date(self, value):
        return self.date_utils.parse_db_date(value)

    def format_date(self, value):
        return self.date_utils.format_date_for_display(value)
