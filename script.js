document.addEventListener('DOMContentLoaded', () => {
    const configUpload = document.getElementById('config-upload');
    const runScraperBtn = document.getElementById('run-scraper-btn');
    const runProcessingBtn = document.getElementById('run-processing-btn');
    const runPmaxBtn = document.getElementById('run-pmax-btn');
    const runShoppingBtn = document.getElementById('run-shopping-btn');
    const statusDiv = document.getElementById('status');
    const resultsArea = document.getElementById('results-area');

    const controlButtons = [runScraperBtn, runProcessingBtn, runPmaxBtn, runShoppingBtn];

    configUpload.addEventListener('change', async (event) => {
        const file = event.target.files[0];
        if (!file) return;

        statusDiv.textContent = 'Uploading config.yaml...';
        controlButtons.forEach(btn => btn.disabled = true);

        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch('/api/upload-config', {
                method: 'POST',
                body: formData,
            });

            if (!response.ok) {
                const errorResult = await response.json();
                throw new Error(errorResult.message || 'Failed to upload config file.');
            }

            const result = await response.json();
            statusDiv.textContent = result.message;
            controlButtons.forEach(btn => btn.disabled = false);

        } catch (error) {
            statusDiv.textContent = `Error: ${error.message}`;
            console.error(error);
        }
    });

    function renderJsonAsTable(json, headers) {
        resultsArea.innerHTML = '';
        const table = document.createElement('table');
        const thead = document.createElement('thead');
        const tbody = document.createElement('tbody');
        
        const headerRow = document.createElement('tr');
        headers.forEach(headerText => {
            const th = document.createElement('th');
            th.textContent = headerText;
            headerRow.appendChild(th);
        });
        thead.appendChild(headerRow);

        for (const category in json) {
            const row = document.createElement('tr');
            const categoryCell = document.createElement('td');
            categoryCell.textContent = category;
            row.appendChild(categoryCell);

            const valueCell = document.createElement('td');
            valueCell.textContent = Array.isArray(json[category]) ? json[category].join(', ') : json[category];
            row.appendChild(valueCell);
            tbody.appendChild(row);
        }

        table.appendChild(thead);
        table.appendChild(tbody);
        resultsArea.appendChild(table);
    }

    function renderSummaryAndFiles(data) {
        resultsArea.innerHTML = '';
        if (data.summary) {
            renderJsonAsTable(data.summary, ['Summary Metric', 'Value']);
        }
        if (data.files) {
            const filesHeader = document.createElement('h3');
            filesHeader.textContent = 'Generated Files';
            resultsArea.appendChild(filesHeader);

            const fileList = document.createElement('ul');
            for (const filename in data.files) {
                const item = document.createElement('li');
                const link = document.createElement('a');
                link.href = data.files[filename];
                link.textContent = filename;
                link.target = '_blank';
                item.appendChild(link);
                fileList.appendChild(item);
            }
            resultsArea.appendChild(fileList);
        }
    }
    
    function renderSimpleLink(data) {
        resultsArea.innerHTML = '';
        const link = document.createElement('a');
        link.href = data.file;
        link.textContent = 'Download Shopping CPC Bids CSV';
        link.target = '_blank';
        resultsArea.appendChild(link);
    }

    async function handleApiCall(button, url, statusText, resultRenderer) {
        statusDiv.textContent = statusText;
        resultsArea.innerHTML = '';
        controlButtons.forEach(btn => btn.disabled = true);

        try {
            const response = await fetch(url);
            if (!response.ok) {
                const errorResult = await response.json();
                throw new Error(errorResult.message || errorResult.error || 'API call failed.');
            }
            const result = await response.json();
            statusDiv.textContent = result.message || 'Operation completed successfully.';
            resultRenderer(result);

        } catch (error) {
            statusDiv.textContent = `Error: ${error.message}`;
            console.error(error);
        } finally {
            controlButtons.forEach(btn => btn.disabled = false);
        }
    }

    runScraperBtn.addEventListener('click', () => handleApiCall(
        runScraperBtn,
        '/api/run-scraper',
        'Running scraper... This may take a minute.',
        (result) => {
            const summary = {
                "Brand Keywords Found": result.brand_keywords,
                "Competitor Keywords Found": result.competitor_keywords
            };
            renderJsonAsTable(summary, ['Category', 'Count']);
        }
    ));

    runProcessingBtn.addEventListener('click', () => handleApiCall(
        runProcessingBtn,
        '/api/run-processing',
        'Processing keywords... This may take some time.',
        renderSummaryAndFiles
    ));

    runPmaxBtn.addEventListener('click', () => handleApiCall(
        runPmaxBtn,
        '/api/run-pmax-themes',
        'Generating Performance Max themes...',
        (result) => renderJsonAsTable(result, ['Theme Category', 'Ad Groups'])
    ));

    runShoppingBtn.addEventListener('click', () => handleApiCall(
        runShoppingBtn,
        '/api/run-shopping-bids',
        'Calculating shopping bids...',
        renderSimpleLink
    ));
});
