PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS sources(id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, name TEXT NOT NULL, url TEXT NOT NULL, license TEXT NOT NULL, attribution TEXT NOT NULL, coverage TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS dataset_registry(id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL REFERENCES sources(id), dataset TEXT NOT NULL, sha256 TEXT, row_count INTEGER, updated_at TEXT, UNIQUE(source_id,dataset));
CREATE TABLE IF NOT EXISTS import_history(id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL REFERENCES sources(id), started_at TEXT NOT NULL, status TEXT NOT NULL, received INTEGER, imported INTEGER, skipped INTEGER, errors INTEGER, message TEXT);
CREATE TABLE IF NOT EXISTS organization_categories(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS regions(
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL, type TEXT, code_prefix TEXT, okato TEXT, oktmo TEXT, fias_id TEXT, iso_code TEXT, source_name TEXT, status_note TEXT,
  source_id INTEGER NOT NULL REFERENCES sources(id), source_url TEXT NOT NULL, collected_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  data_license TEXT NOT NULL, original_id TEXT NOT NULL, confidence REAL NOT NULL, raw_data TEXT, is_active INTEGER NOT NULL DEFAULT 1,
  UNIQUE(source_id, original_id)
);
CREATE TABLE IF NOT EXISTS municipalities(
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL, region_id INTEGER REFERENCES regions(id), oktmo TEXT,
  source_id INTEGER NOT NULL REFERENCES sources(id), source_url TEXT NOT NULL, collected_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  data_license TEXT NOT NULL, original_id TEXT NOT NULL, confidence REAL NOT NULL, raw_data TEXT, is_active INTEGER NOT NULL DEFAULT 1,
  UNIQUE(source_id, original_id)
);
CREATE TABLE IF NOT EXISTS settlements(
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL, type TEXT, region_id INTEGER REFERENCES regions(id), municipality_id INTEGER REFERENCES municipalities(id), municipality_name TEXT, source_region TEXT, oktmo TEXT, okato TEXT, fias_id TEXT, postal_code TEXT, lat REAL, lon REAL,
  source_id INTEGER NOT NULL REFERENCES sources(id), source_url TEXT NOT NULL, collected_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  data_license TEXT NOT NULL, original_id TEXT NOT NULL, confidence REAL NOT NULL, raw_data TEXT, is_active INTEGER NOT NULL DEFAULT 1,
  UNIQUE(source_id, original_id)
);
CREATE TABLE IF NOT EXISTS addresses(
  id INTEGER PRIMARY KEY,
  full_address TEXT NOT NULL, level TEXT, region_id INTEGER REFERENCES regions(id), settlement_id INTEGER REFERENCES settlements(id), postal_code TEXT, fias_id TEXT,
  source_id INTEGER NOT NULL REFERENCES sources(id), source_url TEXT NOT NULL, collected_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  data_license TEXT NOT NULL, original_id TEXT NOT NULL, confidence REAL NOT NULL, raw_data TEXT, is_active INTEGER NOT NULL DEFAULT 1,
  UNIQUE(source_id, original_id)
);
CREATE TABLE IF NOT EXISTS organizations(
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL, category_id INTEGER REFERENCES organization_categories(id), website TEXT, address TEXT, region_id INTEGER REFERENCES regions(id), settlement_name TEXT, lat REAL, lon REAL,
  source_id INTEGER NOT NULL REFERENCES sources(id), source_url TEXT NOT NULL, collected_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  data_license TEXT NOT NULL, original_id TEXT NOT NULL, confidence REAL NOT NULL, raw_data TEXT, is_active INTEGER NOT NULL DEFAULT 1,
  UNIQUE(source_id, original_id)
);
CREATE TABLE IF NOT EXISTS organization_contacts(
  id INTEGER PRIMARY KEY,
  organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE, kind TEXT NOT NULL, value TEXT NOT NULL,
  source_id INTEGER NOT NULL REFERENCES sources(id), source_url TEXT NOT NULL, collected_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  data_license TEXT NOT NULL, original_id TEXT NOT NULL, confidence REAL NOT NULL, raw_data TEXT, is_active INTEGER NOT NULL DEFAULT 1,
  UNIQUE(source_id, original_id)
);
CREATE TABLE IF NOT EXISTS government_entities(
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL, kind TEXT, address TEXT, region_id INTEGER REFERENCES regions(id), settlement_name TEXT,
  source_id INTEGER NOT NULL REFERENCES sources(id), source_url TEXT NOT NULL, collected_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  data_license TEXT NOT NULL, original_id TEXT NOT NULL, confidence REAL NOT NULL, raw_data TEXT, is_active INTEGER NOT NULL DEFAULT 1,
  UNIQUE(source_id, original_id)
);
CREATE TABLE IF NOT EXISTS procurements(
  id INTEGER PRIMARY KEY,
  title TEXT NOT NULL, amount REAL, published_at TEXT, region_id INTEGER REFERENCES regions(id),
  source_id INTEGER NOT NULL REFERENCES sources(id), source_url TEXT NOT NULL, collected_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  data_license TEXT NOT NULL, original_id TEXT NOT NULL, confidence REAL NOT NULL, raw_data TEXT, is_active INTEGER NOT NULL DEFAULT 1,
  UNIQUE(source_id, original_id)
);
CREATE TABLE IF NOT EXISTS statistics(
  id INTEGER PRIMARY KEY,
  indicator TEXT NOT NULL, value REAL NOT NULL, unit TEXT, period TEXT, settlement_id INTEGER REFERENCES settlements(id), region_id INTEGER REFERENCES regions(id),
  source_id INTEGER NOT NULL REFERENCES sources(id), source_url TEXT NOT NULL, collected_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  data_license TEXT NOT NULL, original_id TEXT NOT NULL, confidence REAL NOT NULL, raw_data TEXT, is_active INTEGER NOT NULL DEFAULT 1,
  UNIQUE(source_id, original_id)
);
CREATE TABLE IF NOT EXISTS classifiers(
  id INTEGER PRIMARY KEY,
  classifier TEXT NOT NULL, code TEXT NOT NULL, name TEXT NOT NULL, valid_from TEXT,
  source_id INTEGER NOT NULL REFERENCES sources(id), source_url TEXT NOT NULL, collected_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  data_license TEXT NOT NULL, original_id TEXT NOT NULL, confidence REAL NOT NULL, raw_data TEXT, is_active INTEGER NOT NULL DEFAULT 1,
  UNIQUE(source_id, original_id)
);
CREATE TABLE IF NOT EXISTS documents(
  id INTEGER PRIMARY KEY,
  title TEXT NOT NULL, published_at TEXT, file_url TEXT,
  source_id INTEGER NOT NULL REFERENCES sources(id), source_url TEXT NOT NULL, collected_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  data_license TEXT NOT NULL, original_id TEXT NOT NULL, confidence REAL NOT NULL, raw_data TEXT, is_active INTEGER NOT NULL DEFAULT 1,
  UNIQUE(source_id, original_id)
);
CREATE TABLE IF NOT EXISTS entity_identifiers(
  id INTEGER PRIMARY KEY,
  entity_type TEXT NOT NULL, entity_id INTEGER NOT NULL, scheme TEXT NOT NULL, value TEXT NOT NULL,
  source_id INTEGER NOT NULL REFERENCES sources(id), source_url TEXT NOT NULL, collected_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  data_license TEXT NOT NULL, original_id TEXT NOT NULL, confidence REAL NOT NULL, raw_data TEXT, is_active INTEGER NOT NULL DEFAULT 1,
  UNIQUE(source_id, original_id)
);
CREATE TABLE IF NOT EXISTS geographic_aliases(
  id INTEGER PRIMARY KEY,
  entity_type TEXT NOT NULL, entity_id INTEGER NOT NULL, alias TEXT NOT NULL, lang TEXT,
  source_id INTEGER NOT NULL REFERENCES sources(id), source_url TEXT NOT NULL, collected_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  data_license TEXT NOT NULL, original_id TEXT NOT NULL, confidence REAL NOT NULL, raw_data TEXT, is_active INTEGER NOT NULL DEFAULT 1,
  UNIQUE(source_id, original_id)
);
CREATE INDEX IF NOT EXISTS ix_regions_code_prefix ON regions(code_prefix);
CREATE INDEX IF NOT EXISTS ix_municipalities_region_id_name ON municipalities(region_id,name);
CREATE INDEX IF NOT EXISTS ix_municipalities_oktmo ON municipalities(oktmo);
CREATE INDEX IF NOT EXISTS ix_settlements_region_id_name ON settlements(region_id,name);
CREATE INDEX IF NOT EXISTS ix_settlements_oktmo ON settlements(oktmo);
CREATE INDEX IF NOT EXISTS ix_settlements_municipality_id ON settlements(municipality_id);
CREATE INDEX IF NOT EXISTS ix_addresses_region_id ON addresses(region_id);
CREATE INDEX IF NOT EXISTS ix_organizations_region_id ON organizations(region_id);
CREATE INDEX IF NOT EXISTS ix_organization_contacts_organization_id ON organization_contacts(organization_id);
CREATE INDEX IF NOT EXISTS ix_government_entities_region_id ON government_entities(region_id);
CREATE INDEX IF NOT EXISTS ix_statistics_settlement_id ON statistics(settlement_id);
CREATE INDEX IF NOT EXISTS ix_classifiers_classifier_code ON classifiers(classifier,code);
CREATE INDEX IF NOT EXISTS ix_entity_identifiers_entity_type_entity_id ON entity_identifiers(entity_type,entity_id);
CREATE INDEX IF NOT EXISTS ix_entity_identifiers_scheme_value ON entity_identifiers(scheme,value);
CREATE INDEX IF NOT EXISTS ix_geographic_aliases_entity_type_entity_id ON geographic_aliases(entity_type,entity_id);
CREATE VIRTUAL TABLE IF NOT EXISTS search_index USING fts5(name, extra, entity_type UNINDEXED, entity_id UNINDEXED, region_id UNINDEXED, tokenize='unicode61 remove_diacritics 2', prefix='2 3 4');
