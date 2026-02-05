"""Seed the Schools table with all 17 Canadian MD-granting medical schools."""

from sqlalchemy.orm import Session

from src.db.models import School

CANADIAN_MD_SCHOOLS = [
    {
        "name": "University of British Columbia",
        "province": "BC",
        "website_url": "https://www.med.ubc.ca/",
        "admissions_url": "https://mdprogram.med.ubc.ca/admissions/",
        "domain": "ubc.ca",
    },
    {
        "name": "University of Alberta",
        "province": "AB",
        "website_url": "https://www.ualberta.ca/medicine/",
        "admissions_url": "https://www.ualberta.ca/medicine/programs/md/admissions/",
        "domain": "ualberta.ca",
    },
    {
        "name": "University of Calgary",
        "province": "AB",
        "website_url": "https://cumming.ucalgary.ca/",
        "admissions_url": "https://cumming.ucalgary.ca/mdprogram/admissions",
        "domain": "ucalgary.ca",
    },
    {
        "name": "University of Saskatchewan",
        "province": "SK",
        "website_url": "https://medicine.usask.ca/",
        "admissions_url": "https://medicine.usask.ca/programs/medicine.php",
        "domain": "usask.ca",
    },
    {
        "name": "University of Manitoba",
        "province": "MB",
        "website_url": "https://umanitoba.ca/medicine/",
        "admissions_url": "https://umanitoba.ca/medicine/education/undergraduate-medical-education/admissions",
        "domain": "umanitoba.ca",
    },
    {
        "name": "Western University",
        "province": "ON",
        "website_url": "https://www.schulich.uwo.ca/",
        "admissions_url": "https://www.schulich.uwo.ca/medicine/undergraduate/admissions/",
        "domain": "uwo.ca",
    },
    {
        "name": "McMaster University",
        "province": "ON",
        "website_url": "https://mdprogram.mcmaster.ca/",
        "admissions_url": "https://mdprogram.mcmaster.ca/md-program/admissions",
        "domain": "mcmaster.ca",
    },
    {
        "name": "University of Toronto",
        "province": "ON",
        "website_url": "https://md.utoronto.ca/",
        "admissions_url": "https://md.utoronto.ca/admissions",
        "domain": "utoronto.ca",
    },
    {
        "name": "Queen's University",
        "province": "ON",
        "website_url": "https://meds.queensu.ca/",
        "admissions_url": "https://meds.queensu.ca/academics/undergraduate/prospective-students/admissions",
        "domain": "queensu.ca",
    },
    {
        "name": "University of Ottawa",
        "province": "ON",
        "website_url": "https://med.uottawa.ca/",
        "admissions_url": "https://med.uottawa.ca/undergraduate/admissions",
        "domain": "uottawa.ca",
    },
    {
        "name": "Northern Ontario School of Medicine University",
        "province": "ON",
        "website_url": "https://www.nosm.ca/",
        "admissions_url": "https://www.nosm.ca/education/md-program/admissions/",
        "domain": "nosm.ca",
    },
    {
        "name": "McGill University",
        "province": "QC",
        "website_url": "https://www.mcgill.ca/medicine/",
        "admissions_url": "https://www.mcgill.ca/medadmissions/",
        "domain": "mcgill.ca",
    },
    {
        "name": "Universit\u00e9 de Montr\u00e9al",
        "province": "QC",
        "website_url": "https://medfam.umontreal.ca/",
        "admissions_url": "https://medfam.umontreal.ca/etudes/doctorat-en-medecine/admission/",
        "domain": "umontreal.ca",
    },
    {
        "name": "Universit\u00e9 de Sherbrooke",
        "province": "QC",
        "website_url": "https://www.usherbrooke.ca/medecine/",
        "admissions_url": "https://www.usherbrooke.ca/admission/programme/262/doctorat-en-medecine/",
        "domain": "usherbrooke.ca",
    },
    {
        "name": "Universit\u00e9 Laval",
        "province": "QC",
        "website_url": "https://www.fmed.ulaval.ca/",
        "admissions_url": "https://www.fmed.ulaval.ca/etudes/doctorat-en-medecine/admission/",
        "domain": "ulaval.ca",
    },
    {
        "name": "Dalhousie University",
        "province": "NS",
        "website_url": "https://medicine.dal.ca/",
        "admissions_url": "https://medicine.dal.ca/departments/core-units/admissions.html",
        "domain": "dal.ca",
    },
    {
        "name": "Memorial University of Newfoundland",
        "province": "NL",
        "website_url": "https://www.med.mun.ca/",
        "admissions_url": "https://www.med.mun.ca/Admissions.aspx",
        "domain": "mun.ca",
    },
]


def seed_schools(session: Session) -> int:
    """Insert schools that don't already exist. Returns count of newly inserted."""
    existing = {s.name for s in session.query(School.name).all()}
    count = 0
    for data in CANADIAN_MD_SCHOOLS:
        if data["name"] not in existing:
            session.add(School(**data))
            count += 1
    if count:
        session.commit()
    return count
