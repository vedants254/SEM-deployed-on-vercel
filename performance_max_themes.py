import pandas as pd
import yaml
from collections import defaultdict
from vercel_blob import get
import io

def generate_performance_max_themes_from_blob():
    """
    Generates Performance Max themes by reading data from Vercel Blob storage.
    """
    try:
        # Read config.yaml from Vercel Blob
        config_blob = get('config.yaml')
        config = yaml.safe_load(config_blob.read())

        # Read keyword_research_results.csv from Vercel Blob
        # This file will be created by the keyword processing script
        csv_blob = get('keyword_research_results.csv')
        # Use io.BytesIO to read the CSV content into pandas
        df = pd.read_csv(io.BytesIO(csv_blob.read()))

    except Exception as e:
        # Handle cases where files are not found in the blob store
        return {"error": f"Failed to read data from blob storage: {str(e)}"}

    category_terms = config.get('category_terms', [])
    service_locations = config.get('service_locations', [])
    brand_name = config.get('brand', {}).get('name', 'brand')
    competitor_name = config.get('competitor', {}).get('name', 'competitor')

    themes = defaultdict(list)
    ad_groups = df['ad_group'].unique()

    for group in ad_groups:
        group_lower = group.lower()
        
        if brand_name.lower() in group_lower:
            themes["Brand Themes"].append(group)
        elif competitor_name.lower() in group_lower:
            themes["Competitor Themes"].append(group)

        for term in category_terms:
            if term.lower() in group_lower:
                themes[f"Category - {term.title()}"].append(group)

        for location in service_locations:
            if location.lower() in group_lower:
                themes[f"Location - {location.title()}"].append(group)
        
        if not any(term.lower() in group_lower for term in category_terms + service_locations + [brand_name.lower(), competitor_name.lower()]):
             themes["General Themes"].append(group)

    for theme, adgroups in themes.items():
        themes[theme] = sorted(list(set(adgroups)))

    # Instead of writing to a file, return the JSON object
    return themes
