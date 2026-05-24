// Aetherflow Analytics Client Application Logic

document.addEventListener('DOMContentLoaded', () => {
    // ----------------------------------------------------
    // GLOBAL APP STATE
    // ----------------------------------------------------
    let loadedData = null;
    let columns = [];
    let numericalColumns = [];
    let filename = "";
    
    // Track parameters of the last executed analysis for reporting and replication script
    let lastAnalysis = {
        type: "",
        params: {}
    };

    // DOM Elements
    const navItems = document.querySelectorAll('.nav-item');
    const sections = document.querySelectorAll('.pane-section');
    const paneTitle = document.getElementById('pane-title');
    const activeDataDot = document.getElementById('active-data-dot');
    const activeDataName = document.getElementById('active-data-name');
    
    // Toasts
    const toastEl = document.getElementById('toast-el');
    const toastText = document.getElementById('toast-text');

    function showToast(message, type = 'info') {
        toastText.textContent = message;
        toastEl.className = 'toast'; // reset
        if (type === 'success') toastEl.classList.add('toast-success');
        if (type === 'error') toastEl.classList.add('toast-error');
        toastEl.classList.add('show');
        setTimeout(() => toastEl.classList.remove('show'), 3500);
    }

    // ----------------------------------------------------
    // SIDEBAR NAVIGATION
    // ----------------------------------------------------
    navItems.forEach(item => {
        item.addEventListener('click', () => {
            const id = item.id;
            
            // Set active class in sidebar
            navItems.forEach(i => i.classList.remove('active'));
            item.classList.add('active');
            
            // Set active pane section
            sections.forEach(s => s.classList.remove('active'));
            
            const targetPaneId = id.replace('nav-', 'pane-') + '-content';
            const targetPane = document.getElementById(targetPaneId);
            if (targetPane) {
                targetPane.classList.add('active');
            }
            
            // Update title
            const name = item.querySelector('span').textContent;
            paneTitle.textContent = name;
        });
    });

    // ----------------------------------------------------
    // FILE UPLOAD AND FILE DROPZONE
    // ----------------------------------------------------
    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('file-input');

    dropzone.addEventListener('click', () => fileInput.click());
    
    dropzone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropzone.classList.add('dragover');
    });
    
    dropzone.addEventListener('dragleave', () => {
        dropzone.classList.remove('dragover');
    });
    
    dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropzone.classList.remove('dragover');
        if (e.dataTransfer.files.length > 0) {
            handleFileUpload(e.dataTransfer.files[0]);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileUpload(e.target.files[0]);
        }
    });

    function handleFileUpload(file) {
        const formData = new FormData();
        formData.append('file', file);
        
        showToast(`Uploading ${file.name}...`, 'info');
        
        fetch('/api/upload', {
            method: 'POST',
            body: formData
        })
        .then(res => {
            if (!res.ok) return res.json().then(err => { throw new Error(err.detail || 'Upload failed') });
            return res.json();
        })
        .then(data => {
            setAppDataset(data);
            showToast(`Loaded ${data.filename} (${data.row_count} rows)`, 'success');
        })
        .catch(err => {
            showToast(err.message, 'error');
            console.error(err);
        });
    }

    // ----------------------------------------------------
    // LOAD SAMPLE DATASETS
    // ----------------------------------------------------
    const samples = {
        'sample-dose-response': 'dose_response',
        'sample-spectroscopy': 'spectroscopy',
        'sample-pca': 'high_dim_cells',
        'sample-batch': 'batch_trends'
    };

    Object.entries(samples).forEach(([elId, name]) => {
        document.getElementById(elId).addEventListener('click', () => {
            showToast(`Loading sample dataset: ${name}...`, 'info');
            fetch(`/api/sample/${name}`)
            .then(res => {
                if (!res.ok) throw new Error("Could not load sample data.");
                return res.json();
            })
            .then(data => {
                setAppDataset(data);
                showToast(`Loaded ${data.filename} (${data.row_count} rows)`, 'success');
            })
            .catch(err => showToast(err.message, 'error'));
        });
    });

    // ----------------------------------------------------
    // APP DATA STATE & WIDGET INJECTION
    // ----------------------------------------------------
    function setAppDataset(data) {
        loadedData = data.data;
        columns = data.columns;
        numericalColumns = data.numerical_columns;
        filename = data.filename;
        
        // Update sidebar status
        activeDataDot.classList.add('active');
        activeDataName.textContent = filename;
        activeDataName.title = filename;
        
        // Show metadata card in home pane
        document.getElementById('dataset-metadata-card').style.display = 'block';
        document.getElementById('meta-filename').textContent = filename;
        document.getElementById('meta-rows').textContent = data.row_count;
        document.getElementById('meta-cols').textContent = columns.length;
        
        const metadataTypesBody = document.querySelector('#metadata-types-table tbody');
        metadataTypesBody.innerHTML = '';
        
        columns.forEach(col => {
            const isNumeric = numericalColumns.includes(col);
            const row = document.createElement('tr');
            row.innerHTML = `
                <td><b>${col}</b></td>
                <td><span style="color: ${isNumeric ? 'var(--accent-cyan)' : 'var(--accent-purple)'}">${isNumeric ? 'Numerical float64' : 'Categorical string'}</span></td>
            `;
            metadataTypesBody.appendChild(row);
        });
        
        // Update dropdown selector elements in all pane views
        populateColumnSelectors();
    }

    function populateColumnSelectors() {
        // Find all elements with classes
        const xSelectors = document.querySelectorAll('.column-selector-x');
        const yLists = document.querySelectorAll('.column-selector-y-list');
        const numericDropdowns = [
            document.getElementById('spec-y-col'),
            document.getElementById('trend-y-col'),
            document.getElementById('stats-val-col')
        ];
        const categoricalDropdowns = [
            document.getElementById('trend-group-col'),
            document.getElementById('stats-group-col')
        ];
        
        // Populate X selectors (any numeric column is good for X)
        xSelectors.forEach(select => {
            select.innerHTML = '';
            numericalColumns.forEach(col => {
                select.innerHTML += `<option value="${col}">${col}</option>`;
            });
        });
        
        // Populate specific numeric dropdowns
        numericDropdowns.forEach(select => {
            if (!select) return;
            select.innerHTML = '';
            numericalColumns.forEach(col => {
                select.innerHTML += `<option value="${col}">${col}</option>`;
            });
        });
        
        // Populate categorical selectors (include all cols, but prioritize non-numeric or low cardinality)
        categoricalDropdowns.forEach(select => {
            if (!select) return;
            select.innerHTML = select.id.includes('trend-group-col') ? '<option value="">None (Combine All)</option>' : '';
            columns.forEach(col => {
                select.innerHTML += `<option value="${col}">${col}</option>`;
            });
        });
        
        // Populate Y checkbox list in Scientific Pane (Dose Response Curves)
        yLists.forEach(div => {
            div.innerHTML = '';
            numericalColumns.forEach(col => {
                div.innerHTML += `
                    <div class="checkbox-item">
                        <input type="checkbox" name="sci-y-cols" id="sci-y-${col}" value="${col}">
                        <label for="sci-y-${col}">${col}</label>
                    </div>
                `;
            });
        });
        
        // Set smart default variables based on dataset
        if (filename.includes("dose_response")) {
            selectValueInDropdown('sci-x-col', 'Concentration_M');
            checkYColumnBox('Compound_A');
            checkYColumnBox('Compound_B');
            checkYColumnBox('Compound_C');
        } else if (filename.includes("spectroscopy")) {
            document.getElementById('sci-fit-model').value = 'spectroscopy';
            toggleSciFitFields();
            selectValueInDropdown('sci-x-col', 'Wavelength');
            selectValueInDropdown('spec-y-col', 'Sample_A');
        } else if (filename.includes("high_dim")) {
            // Suggest PCA or Stats
            selectValueInDropdown('stats-group-col', 'Treatment');
            selectValueInDropdown('stats-val-col', 'Cell_Area_um2');
        } else if (filename.includes("batch")) {
            selectValueInDropdown('trend-x-col', 'Time_Hours');
            selectValueInDropdown('trend-y-col', 'Biomass_gL');
            selectValueInDropdown('trend-group-col', 'Batch');
        }
    }

    function selectValueInDropdown(elementId, value) {
        const el = document.getElementById(elementId);
        if (el && el.querySelector(`option[value="${value}"]`)) {
            el.value = value;
        }
    }

    function checkYColumnBox(value) {
        const cb = document.querySelector(`input[name="sci-y-cols"][value="${value}"]`);
        if (cb) cb.checked = true;
    }

    // ----------------------------------------------------
    // PLOTLY PLOT DESIGN THEMES
    // ----------------------------------------------------
    const colorsPalette = [
        '#06B6D4', // Cyan
        '#8B5CF6', // Purple
        '#10B981', // Emerald Green
        '#F59E0B', // Amber
        '#EC4899', // Pink
        '#3B82F6', // Blue
        '#EF4444'  // Red
    ];

    const plotlyDarkTheme = {
        paper_bgcolor: 'rgba(11, 15, 25, 0)',
        plot_bgcolor: 'rgba(20, 27, 45, 0.45)',
        font: {
            family: 'Outfit, sans-serif',
            color: '#F3F4F6',
            size: 12
        },
        xaxis: {
            gridcolor: 'rgba(255, 255, 255, 0.06)',
            linecolor: 'rgba(255, 255, 255, 0.12)',
            zerolinecolor: 'rgba(255, 255, 255, 0.12)',
            tickfont: { color: '#9CA3AF' },
            title: { font: { size: 13, color: '#F3F4F6' } }
        },
        yaxis: {
            gridcolor: 'rgba(255, 255, 255, 0.06)',
            linecolor: 'rgba(255, 255, 255, 0.12)',
            zerolinecolor: 'rgba(255, 255, 255, 0.12)',
            tickfont: { color: '#9CA3AF' },
            title: { font: { size: 13, color: '#F3F4F6' } }
        },
        margin: { l: 60, r: 40, t: 40, b: 50 },
        legend: {
            bgcolor: 'rgba(11, 15, 25, 0.95)',
            bordercolor: 'rgba(255, 255, 255, 0.08)',
            borderwidth: 1,
            font: { size: 11 }
        }
    };

    // ----------------------------------------------------
    // SCIENTIFIC PLOTS PANE LOGIC
    // ----------------------------------------------------
    const sciFitModelSelect = document.getElementById('sci-fit-model');
    const groupDoseY = document.getElementById('sci-group-dose-y');
    const specSettingsGroup = document.getElementById('spectroscopy-settings-group');
    const specBaselineMethod = document.getElementById('spec-baseline-method');
    const specPolyOrderGroup = document.getElementById('spec-poly-order-group');
    const specProminenceRange = document.getElementById('spec-prominence');
    const specProminenceVal = document.getElementById('spec-prominence-val');

    function toggleSciFitFields() {
        if (sciFitModelSelect.value === 'dose-response') {
            groupDoseY.style.display = 'block';
            specSettingsGroup.style.display = 'none';
            document.getElementById('sci-x-label').textContent = "Concentration Variable (X)";
        } else {
            groupDoseY.style.display = 'none';
            specSettingsGroup.style.display = 'flex';
            document.getElementById('sci-x-label').textContent = "Wavelength / Axis (X)";
            toggleSpecPolyGroup();
        }
    }

    function toggleSpecPolyGroup() {
        if (specBaselineMethod.value === 'polynomial') {
            specPolyOrderGroup.style.display = 'block';
        } else {
            specPolyOrderGroup.style.display = 'none';
        }
    }

    sciFitModelSelect.addEventListener('change', toggleSciFitFields);
    specBaselineMethod.addEventListener('change', toggleSpecPolyGroup);
    specProminenceRange.addEventListener('input', (e) => {
        specProminenceVal.textContent = e.target.value;
    });

    document.getElementById('btn-run-sci').addEventListener('click', () => {
        if (!loadedData) return showToast("Please upload a file or load a sample dataset first.", "error");
        
        const mode = sciFitModelSelect.value;
        const xCol = document.getElementById('sci-x-col').value;
        
        if (mode === 'dose-response') {
            // Get checked boxes
            const checkedBoxes = document.querySelectorAll('input[name="sci-y-cols"]:checked');
            if (checkedBoxes.length === 0) return showToast("Select at least one curve (Y) to fit.", "error");
            
            const yCols = Array.from(checkedBoxes).map(cb => cb.value);
            
            showToast("Fitting Dose-Response curves...", "info");
            
            fetch('/api/analyze/dose-response', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    data: loadedData,
                    conc_col: xCol,
                    resp_cols: yCols
                })
            })
            .then(res => res.json())
            .then(data => {
                plotDoseResponse(xCol, data);
                updateSciConsoleDoseResponse(data);
                
                // Track analysis state
                lastAnalysis.type = "dose-response";
                lastAnalysis.params = {
                    conc_col: xCol,
                    resp_cols: yCols
                };
                
                showToast("Dose-Response fits completed.", "success");
            })
            .catch(err => showToast(err.message, "error"));
            
        } else {
            // Spectroscopy
            const yCol = document.getElementById('spec-y-col').value;
            const baselineMethod = specBaselineMethod.value;
            const polyOrder = parseInt(document.getElementById('spec-poly-order').value) || 2;
            const prominence = parseFloat(specProminenceRange.value) || 0.02;
            const minDist = parseInt(document.getElementById('spec-min-dist').value) || 10;
            
            showToast("Subtracting baseline & fitting spectral peaks...", "info");
            
            fetch('/api/analyze/spectroscopy', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    data: loadedData,
                    x_col: xCol,
                    y_cols: [yCol],
                    baseline_method: baselineMethod,
                    poly_order: polyOrder,
                    prominence: prominence,
                    min_distance: minDist
                })
            })
            .then(res => res.json())
            .then(data => {
                plotSpectroscopy(xCol, yCol, data[yCol]);
                updateSciConsoleSpectroscopy(yCol, data[yCol]);
                
                lastAnalysis.type = "spectroscopy";
                lastAnalysis.params = {
                    x_col: xCol,
                    y_cols: [yCol],
                    baseline_method: baselineMethod,
                    poly_order: polyOrder,
                    prominence: prominence,
                    min_distance: minDist
                };
                
                showToast("Spectroscopic analysis completed.", "success");
            })
            .catch(err => showToast(err.message, "error"));
        }
    });

    function plotDoseResponse(xCol, fitResults) {
        document.getElementById('sci-placeholder').style.display = 'none';
        
        const traces = [];
        let colorIdx = 0;
        
        Object.entries(fitResults).forEach(([yCol, fit]) => {
            const color = colorsPalette[colorIdx % colorsPalette.length];
            colorIdx++;
            
            // 1. Plot raw scatter points
            const xRaw = loadedData.map(row => row[xCol]).filter(v => v !== null && v > 0);
            const yRaw = loadedData.map(row => row[yCol]).filter((v, i) => loadedData[i][xCol] !== null && loadedData[i][xCol] > 0);
            
            traces.push({
                x: xRaw,
                y: yRaw,
                mode: 'markers',
                name: `${yCol} (Observed)`,
                marker: { color: color, size: 7, opacity: 0.75 }
            });
            
            // 2. Plot fitted smooth line
            if (fit.success) {
                traces.push({
                    x: fit.concs_smooth,
                    y: fit.resps_smooth,
                    mode: 'lines',
                    name: `${yCol} Fit (EC50: ${fit.ec50.toExponential(2)} M)`,
                    line: { color: color, width: 2 }
                });
            }
        });
        
        const layout = {
            ...plotlyDarkTheme,
            title: 'Sigmoidal Dose-Response Curves',
            xaxis: {
                ...plotlyDarkTheme.xaxis,
                title: `${xCol} (Log Molar Scale)`,
                type: 'log'
            },
            yaxis: {
                ...plotlyDarkTheme.yaxis,
                title: 'Response % Value'
            }
        };
        
        Plotly.newPlot('sci-chart', traces, layout, { responsive: true });
    }

    function updateSciConsoleDoseResponse(results) {
        const consoleEl = document.getElementById('sci-console-output');
        let text = "--- SIGMOIDAL FITTING MODEL LOGS ---\n\n";
        
        Object.entries(results).forEach(([yCol, fit]) => {
            text += `Variable Channel: ${yCol}\n`;
            if (fit.success) {
                text += `  Status: SUCCESSFUL FIT\n`;
                text += `  EC50 / IC50:  ${fit.ec50.toExponential(4)} Molar\n`;
                text += `  LogEC50:      ${fit.log_ec50.toFixed(4)} ± ${fit.log_ec50_err.toFixed(4)}\n`;
                text += `  Hill Slope:   ${fit.hill_slope.toFixed(3)} ± ${fit.hill_slope_err.toFixed(3)}\n`;
                text += `  Plateau (Top): ${fit.top.toFixed(2)}% ± ${fit.top_err.toFixed(2)}%\n`;
                text += `  Base (Bottom): ${fit.bottom.toFixed(2)}% ± ${fit.bottom_err.toFixed(2)}%\n`;
                text += `  R-Squared:    ${fit.r_squared.toFixed(4)}\n`;
            } else {
                text += `  Status: FAILED TO FIT\n`;
                text += `  Error:  ${fit.error}\n`;
            }
            text += `\n`;
        });
        
        consoleEl.textContent = text;
    }

    function plotSpectroscopy(xCol, yCol, analysis) {
        document.getElementById('sci-placeholder').style.display = 'none';
        
        const x = loadedData.map(row => row[xCol]);
        const yRaw = loadedData.map(row => row[yCol]);
        
        const traces = [
            // 1. Raw Spectrum
            {
                x: x,
                y: yRaw,
                mode: 'lines',
                name: 'Observed Spectrum (Raw)',
                line: { color: 'rgba(156, 163, 175, 0.4)', width: 1.5, dash: 'dash' }
            },
            // 2. Calculated Baseline
            {
                x: x,
                y: analysis.baseline,
                mode: 'lines',
                name: 'Baseline Drift Model',
                line: { color: '#F59E0B', width: 1.5 }
            },
            // 3. Baseline Subtracted Corrected Spectrum
            {
                x: x,
                y: analysis.corrected,
                mode: 'lines',
                name: 'Corrected Spectrum',
                line: { color: '#06B6D4', width: 2 }
            }
        ];
        
        // 4. Draw peaks
        if (analysis.peaks && analysis.peaks.length > 0) {
            const peakX = analysis.peaks.map(p => p.wavelength);
            const peakY = analysis.peaks.map(p => p.intensity);
            const peakTexts = analysis.peaks.map(p => `${p.wavelength.toFixed(0)}nm`);
            
            traces.push({
                x: peakX,
                y: peakY,
                mode: 'markers+text',
                text: peakTexts,
                textposition: 'top center',
                name: 'Detected Peaks',
                marker: { color: '#EF4444', size: 10, symbol: 'triangle-up' },
                textfont: { color: '#EF4444', size: 11, weight: 'bold' }
            });
        }
        
        const layout = {
            ...plotlyDarkTheme,
            title: `Spectroscopy Baseline Correction & Peak Fit: ${yCol}`,
            xaxis: {
                ...plotlyDarkTheme.xaxis,
                title: `${xCol} (nm)`
            },
            yaxis: {
                ...plotlyDarkTheme.yaxis,
                title: 'Spectral Intensity'
            }
        };
        
        Plotly.newPlot('sci-chart', traces, layout, { responsive: true });
    }

    function updateSciConsoleSpectroscopy(yCol, analysis) {
        const consoleEl = document.getElementById('sci-console-output');
        let text = `--- SPECTROSCOPY ANALYSIS LOGS: ${yCol} ---\n\n`;
        text += `Applied Baseline Subtraction: SUCCESSFUL\n`;
        text += `Detected Peaks Count: ${analysis.peaks.length}\n\n`;
        
        if (analysis.peaks.length > 0) {
            text += `Peak Wavelength (nm)  |  Corrected Intensity  |  Prominence\n`;
            text += `-----------------------------------------------------------\n`;
            analysis.peaks.forEach(p => {
                text += `${p.wavelength.toFixed(2).padEnd(21)} |  ${p.intensity.toFixed(4).padEnd(20)} |  ${p.prominence.toFixed(4)}\n`;
            });
        } else {
            text += `No peaks detected. Try reducing the peak detection prominence factor threshold.`;
        }
        
        consoleEl.textContent = text;
    }

    // ----------------------------------------------------
    // TREND ANALYSIS PANE LOGIC
    // ----------------------------------------------------
    const trendFitTypeSelect = document.getElementById('trend-fit-type');
    const trendPolyDegreeGroup = document.getElementById('trend-poly-degree-group');
    const trendOutlierMethod = document.getElementById('trend-outlier-method');
    const trendOutlierThreshLbl = document.getElementById('trend-outlier-thresh-lbl');

    trendFitTypeSelect.addEventListener('change', () => {
        if (trendFitTypeSelect.value === 'polynomial') {
            trendPolyDegreeGroup.style.display = 'block';
        } else {
            trendPolyDegreeGroup.style.display = 'none';
        }
    });

    trendOutlierMethod.addEventListener('change', () => {
        if (trendOutlierMethod.value === 'iqr') {
            trendOutlierThreshLbl.textContent = "IQR Threshold Factor";
        } else {
            trendOutlierThreshLbl.textContent = "Z-Score Threshold Limit";
        }
    });

    document.getElementById('btn-run-trend').addEventListener('click', () => {
        if (!loadedData) return showToast("Please upload a file or load a sample dataset first.", "error");
        
        const xCol = document.getElementById('trend-x-col').value;
        const yCol = document.getElementById('trend-y-col').value;
        const groupCol = document.getElementById('trend-group-col').value;
        const fitType = trendFitTypeSelect.value;
        const polyOrder = parseInt(document.getElementById('trend-poly-deg').value) || 2;
        const outlierMethod = trendOutlierMethod.value;
        const outlierThreshold = parseFloat(document.getElementById('trend-outlier-thresh').value) || 1.5;
        
        showToast("Fitting regression models & running outlier scans...", "info");
        
        // If there's a grouping column, we will run the fit/outlier logic per group on the backend!
        // For simplicity of API layout, let's execute trend fitting on the selected dataset.
        // We package the data we send:
        fetch('/api/analyze/trend', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                data: loadedData,
                x_col: xCol,
                y_col: yCol,
                fit_type: fitType,
                poly_order: polyOrder,
                outlier_method: outlierMethod,
                outlier_threshold: outlierThreshold
            })
        })
        .then(res => res.json())
        .then(data => {
            plotTrendAnalysis(xCol, yCol, groupCol, data);
            updateTrendConsole(xCol, yCol, data);
            
            lastAnalysis.type = "trend-analysis";
            lastAnalysis.params = {
                x_col: xCol,
                y_col: yCol,
                batch_col: groupCol,
                fit_type: fitType,
                poly_order: polyOrder,
                outlier_method: outlierMethod,
                outlier_threshold: outlierThreshold
            };
            
            showToast("Trend fitting calculations finished.", "success");
        })
        .catch(err => showToast(err.message, "error"));
    });

    function plotTrendAnalysis(xCol, yCol, groupCol, results) {
        document.getElementById('trend-placeholder').style.display = 'none';
        
        const outlierIndices = results.outliers.indices || [];
        const traces = [];
        
        // 1. Group data if requested
        if (groupCol && columns.includes(groupCol)) {
            // Get unique groups
            const groups = [...new Set(loadedData.map(r => r[groupCol]))];
            
            groups.forEach((g, gIdx) => {
                const groupData = loadedData.filter(r => r[groupCol] === g);
                const color = colorsPalette[gIdx % colorsPalette.length];
                
                // Partition into clean and outliers
                const xClean = [];
                const yClean = [];
                const xOutliers = [];
                const yOutliers = [];
                
                groupData.forEach((row, localIdx) => {
                    // Match index back to original array
                    const origIdx = loadedData.indexOf(row);
                    if (outlierIndices.includes(origIdx)) {
                        xOutliers.push(row[xCol]);
                        yOutliers.push(row[yCol]);
                    } else {
                        xClean.push(row[xCol]);
                        yClean.push(row[yCol]);
                    }
                });
                
                // Add clean trace
                traces.push({
                    x: xClean,
                    y: yClean,
                    mode: 'markers+lines',
                    name: `${g}`,
                    marker: { color: color, size: 6 },
                    line: { width: 1.5 }
                });
                
                // Add outlier trace
                if (xOutliers.length > 0) {
                    traces.push({
                        x: xOutliers,
                        y: yOutliers,
                        mode: 'markers',
                        name: `${g} Outliers`,
                        marker: { color: '#EF4444', size: 9, symbol: 'x' },
                        showlegend: false
                    });
                }
            });
        } else {
            // No grouping, just plot simple clean and outlier data
            const xClean = [];
            const yClean = [];
            const xOutliers = [];
            const yOutliers = [];
            
            loadedData.forEach((row, idx) => {
                if (outlierIndices.includes(idx)) {
                    xOutliers.push(row[xCol]);
                    yOutliers.push(row[yCol]);
                } else {
                    xClean.push(row[xCol]);
                    yClean.push(row[yCol]);
                }
            });
            
            traces.push({
                x: xClean,
                y: yClean,
                mode: 'markers',
                name: 'Observed Data',
                marker: { color: '#06B6D4', size: 7 }
            });
            
            if (xOutliers.length > 0) {
                traces.push({
                    x: xOutliers,
                    y: yOutliers,
                    mode: 'markers',
                    name: 'Flagged Outliers',
                    marker: { color: '#EF4444', size: 10, symbol: 'x' }
                });
            }
        }
        
        // 2. Plot regression line
        if (results.fit.success) {
            traces.push({
                x: results.fit.x_smooth,
                y: results.fit.y_smooth,
                mode: 'lines',
                name: `Regression Model Fit`,
                line: { color: '#F59E0B', width: 2.5 }
            });
        }
        
        const layout = {
            ...plotlyDarkTheme,
            title: `Experiment Trend Fitting: ${yCol} vs. ${xCol}`,
            xaxis: { ...plotlyDarkTheme.xaxis, title: xCol },
            yaxis: { ...plotlyDarkTheme.yaxis, title: yCol }
        };
        
        Plotly.newPlot('trend-chart', traces, layout, { responsive: true });
    }

    function updateTrendConsole(xCol, yCol, results) {
        const consoleEl = document.getElementById('trend-console-output');
        let text = "--- REGRESSION MODELING & OUTLIER REPORT ---\n\n";
        
        // Outlier report
        const outliers = results.outliers;
        text += `OUTLIER MONITOR SCAN:\n`;
        text += `  Total outliers flagged: ${outliers.indices.length}\n`;
        if (outliers.indices.length > 0) {
            text += `  Row Index Locations:    [${outliers.indices.join(', ')}]\n`;
            if (outliers.lower_bound !== undefined) {
                text += `  IQR Bounds Thresholds:  Lower: ${outliers.lower_bound.toFixed(4)} | Upper: ${outliers.upper_bound.toFixed(4)}\n`;
            } else if (outliers.mean !== undefined) {
                text += `  Mean:                   ${outliers.mean.toFixed(4)} | StdDev: ${outliers.std.toFixed(4)}\n`;
            }
        } else {
            text += `  No anomalies detected within selected thresholds.\n`;
        }
        
        text += `\n`;
        
        // Regression fit report
        const fit = results.fit;
        text += `REGRESSION FIT RUN:\n`;
        if (fit.success) {
            text += `  Calculated Model:   ${fit.model_type.toUpperCase()}\n`;
            text += `  Fitted Equation:    ${fit.equation}\n`;
            text += `  Coefficient R²:     ${fit.r_squared.toFixed(4)} (Goodness of Fit)\n`;
            if (fit.slope !== undefined) {
                text += `  Slope (m):          ${fit.slope.toFixed(6)}\n`;
                text += `  Y-Intercept (c):    ${fit.intercept.toFixed(6)}\n`;
                text += `  Statistical p-val:  ${fit.p_value.toExponential(4)}\n`;
            }
        } else {
            text += `  Model Fit Status:   FAILED\n`;
            text += `  Reason:             ${fit.error}\n`;
        }
        
        consoleEl.textContent = text;
    }

    // ----------------------------------------------------
    // STATISTICAL INFERENCE PANE LOGIC
    // ----------------------------------------------------
    document.getElementById('btn-run-stats').addEventListener('click', () => {
        if (!loadedData) return showToast("Please upload a file or load a sample dataset first.", "error");
        
        const groupCol = document.getElementById('stats-group-col').value;
        const valCol = document.getElementById('stats-val-col').value;
        const plotType = document.getElementById('stats-plot-type').value;
        
        showToast("Calculating distributions & running statistical tests...", "info");
        
        fetch('/api/analyze/stats', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                data: loadedData,
                group_col: groupCol,
                value_col: valCol
            })
        })
        .then(res => res.json())
        .then(data => {
            plotStatsInference(groupCol, valCol, plotType);
            updateStatsReport(data);
            
            lastAnalysis.type = "stats";
            lastAnalysis.params = {
                group_col: groupCol,
                value_col: valCol
            };
            
            showToast("Statistical calculations finished.", "success");
        })
        .catch(err => showToast(err.message, "error"));
    });

    function plotStatsInference(groupCol, valCol, plotType) {
        document.getElementById('stats-placeholder').style.display = 'none';
        
        const groups = [...new Set(loadedData.map(r => r[groupCol]))];
        const traces = [];
        
        groups.forEach((g, gIdx) => {
            const gVals = loadedData.filter(r => r[groupCol] === g).map(r => r[valCol]).filter(v => v !== null);
            const color = colorsPalette[gIdx % colorsPalette.length];
            
            if (plotType === 'box') {
                traces.push({
                    y: gVals,
                    type: 'box',
                    name: String(g),
                    boxpoints: 'all',
                    jitter: 0.4,
                    pointpos: -1.8,
                    marker: { color: color, size: 4 },
                    line: { width: 1.5 }
                });
            } else if (plotType === 'violin') {
                traces.push({
                    y: gVals,
                    type: 'violin',
                    name: String(g),
                    box: { visible: true, width: 0.15 },
                    meanline: { visible: true },
                    line: { color: color, width: 1.5 },
                    points: 'all',
                    jitter: 0.3
                });
            } else if (plotType === 'bar') {
                // Calculate mean and 95% Confidence Interval for bars
                const mean = gVals.reduce((a,b)=>a+b, 0) / gVals.length;
                
                // Simple standard deviation
                const variance = gVals.reduce((a,b) => a + Math.pow(b - mean, 2), 0) / (gVals.length - 1);
                const sd = Math.sqrt(variance);
                const se = sd / Math.sqrt(gVals.length);
                const ciLimit = 1.96 * se;
                
                traces.push({
                    x: [String(g)],
                    y: [mean],
                    type: 'bar',
                    name: String(g),
                    marker: { color: color },
                    error_y: {
                        type: 'data',
                        array: [ciLimit],
                        visible: true,
                        color: '#F3F4F6',
                        thickness: 1.5,
                        width: 8
                    }
                });
            }
        });
        
        const layout = {
            ...plotlyDarkTheme,
            title: `Grouping Distribution Analysis: ${valCol} by ${groupCol}`,
            xaxis: { ...plotlyDarkTheme.xaxis, title: groupCol },
            yaxis: { ...plotlyDarkTheme.yaxis, title: valCol },
            showlegend: plotType !== 'bar' ? false : true
        };
        
        Plotly.newPlot('stats-chart', traces, layout, { responsive: true });
    }

    function updateStatsReport(results) {
        // Populate Summary Table
        const tbody = document.querySelector('#stats-summary-table tbody');
        tbody.innerHTML = '';
        
        results.summaries.forEach(s => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><b>${s.group}</b></td>
                <td>${s.count}</td>
                <td>${s.mean.toFixed(4)}</td>
                <td>${s.std.toFixed(4)}</td>
                <td>${s.se.toFixed(4)}</td>
                <td>± ${ (1.96 * s.se).toFixed(4) }</td>
            `;
            tbody.appendChild(tr);
        });
        
        // Populate Inference text
        const infBox = document.getElementById('stats-test-container');
        let text = `<div style="font-size: 13px; font-weight: 600; color: #F3F4F6;">Hypothesis Testing Model: <span style="color: var(--accent-cyan)">${results.test_type}</span></div>`;
        text += `<div style="font-size: 12px; margin-top: 5px; color: var(--text-secondary);">Statistic Score: <b>${results.statistic.toFixed(4)}</b> | P-Value Probability: <b>${results.p_value.toExponential(4)}</b>`;
        
        if (results.significant) {
            text += ` <span style="background: rgba(16, 185, 129, 0.15); border: 1px solid rgba(16, 185, 129, 0.3); color: #10B981; padding: 2px 6px; border-radius: 4px; font-size: 10px; font-weight: 700; margin-left: 10px;">STATISTICALLY SIGNIFICANT (p < 0.05)</span>`;
        } else {
            text += ` <span style="background: rgba(239, 68, 68, 0.15); border: 1px solid rgba(239, 68, 68, 0.3); color: var(--accent-red); padding: 2px 6px; border-radius: 4px; font-size: 10px; font-weight: 700; margin-left: 10px;">NOT SIGNIFICANT</span>`;
        }
        text += `</div>`;
        
        // Pairwise comparison display
        if (results.pairwise && results.pairwise.length > 0) {
            text += `<div style="font-size: 11px; margin-top: 8px; color: var(--text-muted); font-weight: 600; text-transform: uppercase;">Pairwise comparisons:</div>`;
            text += `<div style="display: flex; flex-wrap: wrap; gap: 8px; margin-top: 6px;">`;
            results.pairwise.forEach(pair => {
                const sigColor = pair.significance !== 'ns' ? '#10B981' : 'var(--text-muted)';
                text += `
                    <span style="font-size: 11px; padding: 4px 8px; border: 1px solid var(--border-color); background: rgba(255,255,255,0.02); border-radius: 4px; color: var(--text-secondary);">
                        ${pair.group1} vs ${pair.group2}: p = ${pair.p_value.toExponential(2)} (<b style="color: ${sigColor}">${pair.significance}</b>)
                    </span>
                `;
            });
            text += `</div>`;
        }
        
        infBox.innerHTML = text;
    }

    // ----------------------------------------------------
    // WORKFLOW REPRODUCIBILITY & PDF EXPORTS PANE
    // ----------------------------------------------------
    const btnExportWorkflow = document.getElementById('btn-export-workflow');
    const btnExportPdf = document.getElementById('btn-export-pdf');
    const reproduceCodePre = document.getElementById('reproduce-code');

    btnExportWorkflow.addEventListener('click', () => {
        if (!lastAnalysis.type) return showToast("No active analysis configuration. Set up variables and fit a plot model first.", "error");
        
        showToast("Generating code scripts...", "info");
        
        fetch('/api/export/workflow', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                analysis_type: lastAnalysis.type,
                params: lastAnalysis.params,
                filename: filename || "experimental_data.csv"
            })
        })
        .then(res => res.json())
        .then(data => {
            reproduceCodePre.textContent = data.script;
            
            // Auto download file
            const blob = new Blob([data.script], { type: 'text/plain' });
            const link = document.createElement('a');
            link.href = URL.createObjectURL(blob);
            link.download = data.filename;
            link.click();
            
            showToast(`Workflow script downloaded: ${data.filename}`, "success");
        })
        .catch(err => showToast(err.message, "error"));
    });

    btnExportPdf.addEventListener('click', () => {
        if (!lastAnalysis.type) return showToast("Please configure and execute an analysis plot first.", "error");
        
        // Grab active chart based on tab/type
        let chartId = "";
        if (lastAnalysis.type === "dose-response" || lastAnalysis.type === "spectroscopy") {
            chartId = "sci-chart";
        } else if (lastAnalysis.type === "trend-analysis") {
            chartId = "trend-chart";
        } else if (lastAnalysis.type === "stats") {
            chartId = "stats-chart";
        }
        
        const gd = document.getElementById(chartId);
        if (!gd) return showToast("Could not capture chart object.", "error");
        
        showToast("Compiling Report PDF... (Capturing chart layout)", "info");
        
        // Capture Plotly chart as a base64 PNG
        Plotly.toImage(gd, { format: 'png', width: 1200, height: 650 })
        .then(imgBase64 => {
            
            const title = document.getElementById('rep-title').value || "R&D Analytical Report";
            const author = document.getElementById('rep-author').value || "Analyst";
            const project = document.getElementById('rep-project').value || "PRJ-RD";
            const summary = document.getElementById('rep-summary').value || "";
            
            const metadata = {
                "Lead Analyst": author,
                "Project Reference": project,
                "Source Dataset": filename || "Unknown Source",
                "Analysis Type": lastAnalysis.type.toUpperCase(),
                "Compiled Date": new Date().toISOString().split('T')[0]
            };
            
            // Grab statistics summary row elements if available to write in table
            const tableHeaders = [];
            const tableRows = [];
            
            if (lastAnalysis.type === "stats") {
                // Read from stats summary table
                const thEls = document.querySelectorAll('#stats-summary-table th');
                thEls.forEach(th => tableHeaders.push(th.textContent));
                
                const rowEls = document.querySelectorAll('#stats-summary-table tbody tr');
                rowEls.forEach(tr => {
                    const rowData = [];
                    tr.querySelectorAll('td').forEach(td => rowData.push(td.textContent));
                    tableRows.push(rowData);
                });
            } else if (lastAnalysis.type === "dose-response" && document.getElementById('sci-console-output').textContent.includes("--- SIG")) {
                tableHeaders.push("Channel", "EC50 (M)", "Hill Slope", "R²");
                // Parse results console for values
                const textOutput = document.getElementById('sci-console-output').textContent;
                const blocks = textOutput.split("Variable Channel: ").slice(1);
                
                blocks.forEach(blk => {
                    const lines = blk.split("\n");
                    const name = lines[0].trim();
                    let ec50 = "-", hill = "-", r2 = "-";
                    lines.forEach(l => {
                        if (l.includes("EC50 / IC50:")) ec50 = l.split("EC50 / IC50:")[1].trim();
                        if (l.includes("Hill Slope:")) hill = l.split("Hill Slope:")[1].split("±")[0].trim();
                        if (l.includes("R-Squared:")) r2 = l.split("R-Squared:")[1].trim();
                    });
                    tableRows.push([name, ec50, hill, r2]);
                });
            } else {
                // General info
                tableHeaders.push("Variable Property", "Calculation Fitted Output");
                const consoleId = lastAnalysis.type === "trend-analysis" ? "trend-console-output" : "sci-console-output";
                const textLines = document.getElementById(consoleId).textContent.split("\n");
                
                textLines.forEach(l => {
                    if (l.trim() && l.includes(":") && !l.includes("---")) {
                        const parts = l.split(":");
                        tableRows.push([parts[0].trim(), parts[1].trim()]);
                    }
                });
            }
            
            // Send request to server to build PDF
            return fetch('/api/export/pdf', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    title: title,
                    metadata: metadata,
                    summary_text: summary,
                    table_headers: tableHeaders,
                    table_rows: tableRows,
                    charts: [imgBase64]
                })
            });
        })
        .then(res => {
            if (!res.ok) throw new Error("PDF compilation failed.");
            return res.blob();
        })
        .then(blob => {
            const link = document.createElement('a');
            link.href = URL.createObjectURL(blob);
            link.download = `rd_analytics_report_${new Date().toISOString().split('T')[0]}.pdf`;
            link.click();
            showToast("PDF report compiled & downloaded successfully.", "success");
        })
        .catch(err => {
            showToast(err.message, "error");
            console.error(err);
        });
    });

    // ----------------------------------------------------
    // CODE COPY CLIPBOARD
    // ----------------------------------------------------
    document.getElementById('btn-copy-code').addEventListener('click', () => {
        const text = reproduceCodePre.textContent;
        navigator.clipboard.writeText(text)
        .then(() => showToast("Copied script code to clipboard.", "success"))
        .catch(err => showToast("Could not copy script.", "error"));
    });

});
