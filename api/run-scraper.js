const { get, put } = require('@vercel/blob');
const yaml = require('js-yaml');
const WordStreamScraper = require('../wordstream_scraper.js');

module.exports = async (req, res) => {
    try {
        // 1. Instantiate the scraper
        const scraper = new WordStreamScraper();

        // 2. Override the loadConfig method to use Vercel Blob
        scraper.loadConfig = async () => {
            try {
                const blob = await get('config.yaml');
                const fileContents = await blob.text();
                return yaml.load(fileContents);
            } catch (error) {
                // Handle case where config is not yet uploaded
                console.log('⚠️  Config not found in blob storage, using defaults');
                return {
                    scraping: { headless: true, timeout: 60000, retry_attempts: 2, delay_between_requests: 1000 },
                    output: { raw_data_file: 'raw_keywords_data.json' },
                    brand: { url: 'https://www.google.com' },
                    competitor: { url: 'https://www.bing.com' }
                };
            }
        };
        
        // 3. Override the run method to save results to Vercel Blob
        scraper.run = async () => {
            // Load config using the new method
            scraper.config = await scraper.loadConfig();
            
            await scraper.initialize();
            const results = {};

            results.brand = await scraper.scrapeKeywords(scraper.config.brand.url);
            results.competitor = await scraper.scrapeKeywords(scraper.config.competitor.url);

            // Save raw data to Vercel Blob
            const rawDataFile = scraper.config.output.raw_data_file || 'raw_keywords_data.json';
            await put(rawDataFile, JSON.stringify(results, null, 2), { access: 'public' });
            
            console.log(`📁 Raw data saved to Vercel Blob: ${rawDataFile}`);

            await scraper.browser.close();
            return results;
        };

        // 4. Run the scraper
        const results = await scraper.run();

        // 5. Send success response
        res.status(200).json({ 
            message: 'Scraper finished successfully!',
            brand_keywords: results.brand.length,
            competitor_keywords: results.competitor.length
        });

    } catch (error) {
        console.error(error);
        res.status(500).json({ message: `An error occurred: ${error.message}` });
    }
};