       // Set example values
        document.getElementById('ph').value = 7.2;
        document.getElementById('hardness').value = 180;
        document.getElementById('solids').value = 220;
        document.getElementById('chloramines').value = 6.5;
        document.getElementById('sulfate').value = 320;
        document.getElementById('conductivity').value = 420;
        document.getElementById('organic_carbon').value = 3.5;
        document.getElementById('trihalomethanes').value = 65;
        document.getElementById('turbidity').value = 4.0;
        
        // Check model status
        checkModelStatus();
        
        // Event listeners
        document.getElementById('predictBtn').addEventListener('click', getPrediction);
        document.getElementById('resetBtn').addEventListener('click', resetForm);
        
        async function checkModelStatus() {
            try {
                const response = await fetch('http://localhost:5000/health');
                const data = await response.json();
                
                const statusDiv = document.getElementById('modelStatus');
                
                if (data.model_loaded) {
                    statusDiv.className = 'model-status model-online';
                    statusDiv.innerHTML = `
                        ✅ AI Model Loaded Successfully! 
                        <span style="font-weight: normal; font-size: 14px;">
                            (Pipeline with ${data.pipeline_steps} steps)
                        </span>
                    `;
                } else {
                    statusDiv.className = 'model-status model-fallback';
                    statusDiv.innerHTML = '⚠️ Using Rule-Based Fallback Prediction';
                }
            } catch (error) {
                document.getElementById('modelStatus').className = 'model-status';
                document.getElementById('modelStatus').innerHTML = '❌ Server Connection Error';
            }
        }
        
        async function getPrediction() {
            const predictBtn = document.getElementById('predictBtn');
            const loadingDiv = document.getElementById('loadingDiv');
            const resultCard = document.getElementById('resultCard');
            
            // Show loading
            predictBtn.disabled = true;
            loadingDiv.style.display = 'block';
            resultCard.style.opacity = '0.5';
            
            try {
                // Get all values
                const inputs = {
                    ph: document.getElementById('ph').value,
                    hardness: document.getElementById('hardness').value,
                    solids: document.getElementById('solids').value,
                    chloramines: document.getElementById('chloramines').value,
                    sulfate: document.getElementById('sulfate').value,
                    conductivity: document.getElementById('conductivity').value,
                    organic_carbon: document.getElementById('organic_carbon').value,
                    trihalomethanes: document.getElementById('trihalomethanes').value,
                    turbidity: document.getElementById('turbidity').value
                };
                
                // Validate
                for (const [key, value] of Object.entries(inputs)) {
                    if (!value.trim()) {
                        alert(`Please enter a value for ${key}`);
                        return;
                    }
                }
                
                // Send to server
                const response = await fetch('http://localhost:5000/predict', {
                    method: 'POST',
                    headers: {
                       'Content-Type': 'application/json',
                       'Accept': 'application/json'
                   },
                    body: JSON.stringify(inputs)
                });
                
                const result = await response.json();
                
                // Display result
                displayResult(result);
                
            } catch (error) {
                console.error('Error:', error);
                resultCard.className = 'result-card result-not-potable';
                resultCard.innerHTML = `
                    <div class="result-icon">⚠️</div>
                    <div class="result-title">Connection Error</div>
                    <div class="result-message">
                        Could not connect to AI server.<br>
                        Make sure the Flask server is running:<br>
                        <code>python app.py</code>
                    </div>
                `;
            } finally {
                predictBtn.disabled = false;
                loadingDiv.style.display = 'none';
                resultCard.style.opacity = '1';
            }
        }
        
        function displayResult(result) {
            const resultCard = document.getElementById('resultCard');
            const confidence = (result.probability * 100).toFixed(1);
            
            if (result.prediction === 1) {
                resultCard.className = 'result-card result-potable';
                resultCard.innerHTML = `
                    <div class="result-icon">✅</div>
                    <div class="result-title">SAFE TO DRINK</div>
                    <div class="result-confidence">AI Confidence: ${confidence}%</div>
                    <div class="result-message">
                        The water is predicted to be potable (safe for consumption).
                        ${result.status === 'fallback' ? '<br><small>⚠️ Using rule-based prediction</small>' : ''}
                    </div>
                `;
            } else {
                resultCard.className = 'result-card result-not-potable';
                resultCard.innerHTML = `
                    <div class="result-icon">❌</div>
                    <div class="result-title">NOT SAFE TO DRINK</div>
                    <div class="result-confidence">AI Confidence: ${confidence}%</div>
                    <div class="result-message">
                        The water is predicted to be non-potable (unsafe for consumption).
                        ${result.status === 'fallback' ? '<br><small>⚠️ Using rule-based prediction</small>' : ''}
                    </div>
                `;
            }
        }
        
        function resetForm() {
            document.querySelectorAll('input').forEach(input => input.value = '');
            
            // Reset to example values
            document.getElementById('ph').value = 7.2;
            document.getElementById('hardness').value = 180;
            document.getElementById('solids').value = 220;
            document.getElementById('chloramines').value = 6.5;
            document.getElementById('sulfate').value = 320;
            document.getElementById('conductivity').value = 420;
            document.getElementById('organic_carbon').value = 3.5;
            document.getElementById('trihalomethanes').value = 65;
            document.getElementById('turbidity').value = 4.0;
            
            // Reset result card
            const resultCard = document.getElementById('resultCard');
            resultCard.className = 'result-card result-default';
            resultCard.innerHTML = `
                <div class="result-icon">💧</div>
                <div class="result-title">Ready for Analysis</div>
                <div class="result-message">Enter water quality parameters above and click "Get AI Prediction"</div>
            `;
        }
