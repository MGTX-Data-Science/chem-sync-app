from typing import Any

from benchling_sdk.apps.framework import App
from benchling_sdk.helpers.serialization_helpers import fields
from benchling_sdk.models import (
    Molecule,
    CustomEntityCreate,
    CustomEntity,
    NamingStrategy
)

from local_app.lib.logger import get_logger

logger = get_logger()


def create_molecule(app: App, chemical_result: dict[str, Any]) -> Molecule:
    logger.debug("Chemical to create: %s", chemical_result)
    logger.debug(chemical_result)
    print(chemical_result)

    config = app.config_store.config_by_path

    # Retrieve necessary config values first (needed for duplicate check)
    schema_id = config(["Molecules"]).required().value_str()
    cid_number_field = config(["Molecules", "PubChem unique ID"]).required().value_str()
    molecular_weight_field = config(["Molecules", "Molecular Weight"]).required().value_str()
    name_field = config(["Molecules", "Molecule Name"]).required().value_str()
    folder_id = config(["molecules"]).required().value_str()
    
    # Log field IDs for debugging
    logger.debug("Schema ID: %s", schema_id)
    logger.debug("CID Number Field ID: %s", cid_number_field)
    logger.debug("Molecular Weight Field ID: %s", molecular_weight_field)
    logger.debug("Name Field ID: %s", name_field)

    cid_alias = f"{chemical_result['name']}-{chemical_result['cid']}"
    logger.debug("CID alias: %s", cid_alias)
    # Search for existing entity by PubChem unique ID field
    existing_entity = app.benchling.custom_entities.list(
        schema_id=schema_id,
        schema_fields={cid_number_field: str(chemical_result['cid'])},
        page_size=100,
    ).first()

    # You might need to filter manually if 'list' doesn't accept alias search
    if existing_entity:
        logger.info("Entity already exists for alias %s", cid_alias)
        return existing_entity, True

    # Create entity
    entity_create = CustomEntityCreate(
        name=chemical_result["name"],
        schema_id=schema_id,
        folder_id=folder_id,
        #registry_id='src_eiUlVDOn',
        # for live tenant 
        registry_id='src_AhHNa7oM',
        naming_strategy=NamingStrategy.REPLACE_NAMES_FROM_PARTS,
        # this is not the fields names on the schema, but the names of the fields retrieved from pubchem
        fields=fields(
            {
                molecular_weight_field: {"value": chemical_result["molecularWeight"]},
                cid_number_field: {"value": str(chemical_result['cid'])},
                name_field: {"value": chemical_result["name"]},
            }
        ),
    )
    entity = app.benchling.custom_entities.create(entity_create)
    logger.debug("Entity created: %s", entity)
    return entity,False


