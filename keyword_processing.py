import json
import pandas as pd
import yaml
import re
import os
import io
from typing import Dict, List
from vercel_blob import get, put

class KeywordProcessor:
    def __init__(self, config: dict):
        self.config = config

    def assign_ad_group(self, keyword: str) -> str:
        keyword_lower = keyword.lower().strip()
        
        # This method now uses the config passed during initialization
        if self.config.get('brand', {}).get('name', '').lower() in keyword_lower:
            return f"{self.config['brand']['name']} - Brand"
        
        if self.config.get('competitor', {}).get('name', '').lower() in keyword_lower:
            return f"{self.config['competitor']['name']} - Competitor"

        for location in self.config.get('service_locations', []):
            if location.lower() in keyword_lower:
                return f"{location} - Location"

        for category in self.config.get('category_terms', []):
            if category.lower() in keyword_lower:
                return f"{category.title()} - Category"

        return "General Keywords"

    def determine_match_types(self, keyword: str, ad_group: str, search_volume: int) -> List[str]:
        strategy = self.config.get('advanced', {}).get('match_type_strategy', 'intelligent')
        word_count = len(keyword.split())
        if strategy == "conservative":
            return ["Exact", "Phrase"]
        elif strategy == "aggressive":
            return ["Phrase", "Broad"]
        else:  # intelligent
            if "Brand" in ad_group or search_volume > 5000:
                return ["Exact", "Phrase"]
            else:
                return ["Phrase", "Broad"]

    def process_keywords(self, raw_data: dict) -> pd.DataFrame:
        all_keywords = []
        for source, keywords in raw_data.items():
            for keyword_data in keywords:
                keyword_data['source'] = source
                all_keywords.append(keyword_data)
        
        df = pd.DataFrame(all_keywords)
        if df.empty:
            return pd.DataFrame()

        df = df.drop_duplicates(subset=['keyword'], keep='first')
        
        # Simplified filtering logic for serverless environment
        df = df[df['avg_monthly_searches'] >= self.config.get('filters', {}).get('min_search_volume', 0)]
        
        df['ad_group'] = df['keyword'].apply(self.assign_ad_group)
        
        expanded_rows = []
        for _, row in df.iterrows():
            match_types = self.determine_match_types(
                row['keyword'], row['ad_group'], row['avg_monthly_searches']
            )
            for match_type in match_types:
                new_row = row.copy()
                new_row['match_type'] = match_type
                expanded_rows.append(new_row)
        
        return pd.DataFrame(expanded_rows)

    def save_results_to_blob(self, df: pd.DataFrame) -> dict:
        results = {"files": {}}
        # Main file
        main_file_name = self.config.get('output', {}).get('main_file', 'keyword_research_results.csv')
        csv_buffer = io.StringIO()
        df.to_csv(csv_buffer, index=False)
        blob = put(main_file_name, csv_buffer.getvalue(), {'access': 'public'})
        results["files"][main_file_name] = blob['url']

        # Individual ad group files
        if self.config.get('output', {}).get('create_individual_adgroup_files'):
            for ad_group in df['ad_group'].unique():
                ad_group_df = df[df['ad_group'] == ad_group]
                safe_name = re.sub(r'[^\w\s-]', '', ad_group).replace(' ', '_')
                filename = f"adgroup_{safe_name}.csv"
                csv_buffer = io.StringIO()
                ad_group_df.to_csv(csv_buffer, index=False)
                blob = put(filename, csv_buffer.getvalue(), {'access': 'public'})
                results["files"][filename] = blob['url']
        return results

    def get_summary(self, df: pd.DataFrame) -> dict:
        if df.empty:
            return {"error": "No keywords to summarize."}
        unique_keywords = df.drop_duplicates(subset=['keyword'])
        return {
            "Unique Keywords": len(unique_keywords),
            "Total Variations": len(df),
            "Ad Groups": df['ad_group'].nunique(),
            "Avg Search Volume": f"{unique_keywords['avg_monthly_searches'].mean():.0f}",
            "Total Search Volume": f"{unique_keywords['avg_monthly_searches'].sum():,}"
        }

async def run_keyword_processor():
    """Main function to run the keyword processing pipeline from blob storage."""
    try:
        config_blob = await get('config.yaml')
        config = yaml.safe_load(await config_blob.read())

        raw_data_file = config.get('output', {}).get('raw_data_file', 'raw_keywords_data.json')
        raw_data_blob = await get(raw_data_file)
        raw_data = json.loads(await raw_data_blob.read())

    except Exception as e:
        return {"error": f"Failed to load initial data from blob storage: {str(e)}"}

    processor = KeywordProcessor(config)
    processed_df = processor.process_keywords(raw_data)
    
    if processed_df.empty:
        return {"summary": {"message": "No keywords remained after processing."}}

    saved_files = processor.save_results_to_blob(processed_df)
    summary = processor.get_summary(processed_df)

    return {"summary": summary, "files": saved_files['files']}
