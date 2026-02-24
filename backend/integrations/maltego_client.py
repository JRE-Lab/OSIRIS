"""Maltego CE integration — Local Transform Server for OSIRIS entities.

Provides transform endpoints that Maltego CE can call to pull
entity data from the OSIRIS database. Returns MaltegoTransformResponseMessage XML.
"""
from __future__ import annotations
import logging
from xml.etree.ElementTree import Element, SubElement, tostring

logger = logging.getLogger(__name__)


class MaltegoTransformServer:
    """Generates Maltego-compatible XML responses from OSIRIS entity data."""

    # Maltego entity type mapping from OSIRIS types
    TYPE_MAP = {
        "person": "maltego.Person",
        "org": "maltego.Company",
        "location": "maltego.Location",
        "country": "maltego.Location",
        "wallet": "maltego.BTCAddress",
        "ip": "maltego.IPv4Address",
        "vessel": "maltego.Phrase",
        "frequency": "maltego.Phrase",
    }

    def entity_to_maltego_xml(self, entities: list[dict], max_entities: int = 100) -> str:
        """Convert OSIRIS entities to Maltego Transform Response XML."""
        root = Element("MaltegoMessage")
        resp = SubElement(root, "MaltegoTransformResponseMessage")
        ents_el = SubElement(resp, "Entities")

        for ent in entities[:max_entities]:
            etype = self.TYPE_MAP.get(ent.get("entity_type", ""), "maltego.Phrase")
            e = SubElement(ents_el, "Entity", Type=etype)
            val = SubElement(e, "Value")
            val.text = ent.get("name", "Unknown")
            weight = SubElement(e, "Weight")
            weight.text = str(ent.get("confidence", 100))

            # Additional fields
            props = SubElement(e, "AdditionalFields")
            for key in ("module_source", "entity_type", "first_seen", "last_seen"):
                if ent.get(key):
                    af = SubElement(props, "Field", Name=key, DisplayName=key.replace("_", " ").title())
                    af.text = str(ent[key])
            if ent.get("aliases"):
                af = SubElement(props, "Field", Name="aliases", DisplayName="Aliases")
                aliases = ent["aliases"]
                if isinstance(aliases, list):
                    af.text = ", ".join(aliases)
                else:
                    af.text = str(aliases)

        return tostring(root, encoding="unicode", xml_declaration=True)

    def relationships_to_maltego_xml(self, relationships: list[dict], max_rels: int = 100) -> str:
        """Convert OSIRIS relationships to Maltego entity response with edge labels."""
        root = Element("MaltegoMessage")
        resp = SubElement(root, "MaltegoTransformResponseMessage")
        ents_el = SubElement(resp, "Entities")

        for rel in relationships[:max_rels]:
            e = SubElement(ents_el, "Entity", Type="maltego.Phrase")
            val = SubElement(e, "Value")
            val.text = rel.get("target_name", "Unknown")
            weight = SubElement(e, "Weight")
            weight.text = str(int(rel.get("confidence", 0.5) * 100))

            props = SubElement(e, "AdditionalFields")
            for key in ("rel_type", "module_source", "source_name"):
                if rel.get(key):
                    af = SubElement(props, "Field", Name=key, DisplayName=key.replace("_", " ").title())
                    af.text = str(rel[key])

            # Link label
            link = SubElement(e, "EdgeProperties")
            lbl = SubElement(link, "Label")
            lbl.text = rel.get("rel_type", "related-to")

        return tostring(root, encoding="unicode", xml_declaration=True)

    def generate_maltego_config(self, base_url: str = "http://localhost:8000") -> dict:
        """Generate Maltego CE local transform configuration."""
        return {
            "transforms": [
                {
                    "name": "OSIRISSearchEntity",
                    "display": "OSIRIS: Search Entity",
                    "description": "Search OSIRIS intelligence platform for entity matches",
                    "url": f"{base_url}/api/integrations/maltego/search",
                    "input_entity": "maltego.Phrase",
                },
                {
                    "name": "OSIRISGetRelationships",
                    "display": "OSIRIS: Get Relationships",
                    "description": "Get entity relationships from OSIRIS graph",
                    "url": f"{base_url}/api/integrations/maltego/relationships",
                    "input_entity": "maltego.Phrase",
                },
                {
                    "name": "OSIRISGetSignals",
                    "display": "OSIRIS: Get Signals",
                    "description": "Get intelligence signals mentioning this entity",
                    "url": f"{base_url}/api/integrations/maltego/signals",
                    "input_entity": "maltego.Phrase",
                },
            ],
            "settings": {
                "api_base": base_url,
                "version": "1.1.0",
            },
        }


maltego_server = MaltegoTransformServer()
