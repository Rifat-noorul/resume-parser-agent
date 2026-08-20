"""
FastAPI Web Application for Resume Parser Agent & Job Description Fit Scorer.
Provides REST API batch processing endpoints and an interactive candidate leaderboard interface.
"""

import os
import tempfile
from typing import List
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

from src.extractor import extract_text_from_file, ExtractionError
from src.segmenter import segment_resume_text
from src.field_parser import parse_fields
from src.scorer import evaluate_jd_fit
from src.models import CandidateProfile

app = FastAPI(
    title="Resume Parser Agent & JD Fit Scorer",
    description="Grounded, Zero-Hallucination Resume Parser and Job Description Fit Scorer API",
    version="1.0.0"
)

# Enable CORS for external frontend calls if needed
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Read sample target JD for default textarea pre-population
DEFAULT_JD_TEXT = """Senior Python Engineer - Target Job Description

Role Requirements:
* B.S. or M.S. in Computer Science, Software Engineering, or related degree.
* 5+ years of experience as a Senior Python Engineer or Software Engineer.
* Expert proficiency in Python, Pydantic, FastAPI, and PostgreSQL.
* Experience with Docker, CI/CD pipelines, and AWS cloud deployment.
* Proven track record building robust REST APIs and scalable backend microservices.
* Strong knowledge of unit testing, clean architecture, and deterministic data processing."""


@app.get("/", response_class=HTMLResponse)
async def serve_ui():
    """Serve single-page interactive web application UI with batch parser & candidate leaderboard."""
    return f"""<!DOCTYPE html>
<html lang="en" class="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Resume Parser Agent — Intelligence & Grounded Scoring</title>
    <!-- Tailwind CSS CDN -->
    <script src="https://cdn.tailwindcss.com"></script>
    <script>
        tailwind.config = {{
            darkMode: 'class',
            theme: {{
                extend: {{
                    fontFamily: {{
                        sans: ["-apple-system", "BlinkMacSystemFont", "SF Pro Display", "SF Pro Text", "Helvetica Neue", "sans-serif"],
                        mono: ["SF Mono", "Menlo", "Monaco", "Courier New", "monospace"]
                    }},
                    colors: {{
                        apple: {{
                            canvas: '#F5F5F7',
                            canvasDark: '#000000',
                            cardLight: '#FFFFFF',
                            cardDark: '#1C1C1E',
                            blue: '#0071E3',
                            blueHover: '#0077ED',
                            mint: '#34C759',
                            mintDark: '#30D158',
                            amber: '#FF9500',
                            amberDark: '#FF9F0A',
                            greyText: '#86868B',
                            darkText: '#1D1D1F',
                            borderLight: '#E5E5EA',
                            borderDark: '#2C2C2E'
                        }}
                    }}
                }}
            }}
        }}
    </script>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Helvetica Neue", sans-serif;
            -webkit-font-smoothing: antialiased;
            -moz-osx-font-smoothing: grayscale;
        }}
        .apple-card {{
            background-color: rgba(255, 255, 255, 0.85);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid rgba(0, 0, 0, 0.08);
            box-shadow: 0 4px 24px rgba(0, 0, 0, 0.04);
            border-radius: 22px;
        }}
        .dark .apple-card {{
            background-color: rgba(28, 28, 30, 0.75);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.37);
            border-radius: 22px;
        }}
        .apple-nav {{
            background-color: rgba(245, 245, 247, 0.8);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
        }}
        .dark .apple-nav {{
            background-color: rgba(0, 0, 0, 0.8);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
        }}
    </style>
</head>
<body class="bg-apple-canvas dark:bg-apple-canvasDark text-apple-darkText dark:text-slate-100 min-h-screen flex flex-col selection:bg-apple-blue selection:text-white transition-colors duration-300">

    <!-- Translucent Apple Sticky Nav -->
    <header class="apple-nav border-b border-black/5 dark:border-white/10 sticky top-0 z-50 transition-colors duration-300">
        <div class="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 h-14 flex items-center justify-between">
            <div class="flex items-center space-x-3">
                <div class="p-1.5 bg-apple-blue/10 rounded-xl text-apple-blue">
                    <!-- Sparkles / Document Scanner SVG Icon -->
                    <svg class="w-5 h-5 stroke-current" fill="none" viewBox="0 0 24 24" stroke-width="2">
                        <path stroke-linecap="round" stroke-linejoin="round" d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-6.857 2.286L12 21l-2.286-6.857L3 12l6.857-2.286L12 3z" />
                    </svg>
                </div>
                <span class="text-xs font-semibold tracking-tight text-slate-800 dark:text-slate-200">
                    Resume Parser Agent <span class="text-apple-greyText font-normal">&bull; Intelligence & Grounded Scoring</span>
                </span>
            </div>
            <div class="flex items-center space-x-3">
                <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-medium bg-apple-mint/10 text-apple-mint dark:text-apple-mintDark border border-apple-mint/20">
                    <span class="w-1.5 h-1.5 rounded-full bg-apple-mint dark:bg-apple-mintDark mr-1.5 animate-pulse"></span> Batch Engine Ready
                </span>
            </div>
        </div>
    </header>

    <!-- Main Apple Store Container -->
    <main class="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-12">
        
        <!-- Hero Editorial Banner -->
        <div class="space-y-2 text-center md:text-left max-w-3xl">
            <p class="text-xs font-bold tracking-widest text-apple-blue uppercase">RECRUITMENT INTELLIGENCE & LEADERBOARD</p>
            <h1 class="text-3xl sm:text-4xl md:text-5xl font-extrabold tracking-tight text-apple-darkText dark:text-white">
                Evaluation. The most reliable way to score candidate fit.
            </h1>
            <p class="text-base sm:text-lg text-apple-greyText font-normal leading-relaxed pt-1">
                Batch parse up to 10 resumes. Deterministic extraction. Zero hallucination. Ranked candidate leaderboard.
            </p>
        </div>

        <!-- Workbench Grid Section -->
        <div class="grid grid-cols-1 lg:grid-cols-2 gap-8">
            
            <!-- Upload Card -->
            <div class="apple-card p-8 flex flex-col justify-between transition-all duration-300 hover:shadow-[0_12px_40px_rgba(0,0,0,0.06)] dark:hover:shadow-[0_12px_40px_rgba(0,0,0,0.5)]">
                <div class="space-y-5">
                    <div class="flex items-center justify-between">
                        <div class="flex items-center space-x-2">
                            <div class="p-2 bg-apple-blue/10 rounded-xl text-apple-blue">
                                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12"/>
                                </svg>
                            </div>
                            <h2 class="text-base font-semibold text-apple-darkText dark:text-white">Upload Resumes (Up to 10)</h2>
                        </div>
                        <span id="batch-counter-pill" class="text-[11px] font-semibold tracking-wider text-apple-blue bg-apple-blue/10 px-2.5 py-1 rounded-full border border-apple-blue/20">0 / 10 SELECTED</span>
                    </div>

                    <!-- Dropzone -->
                    <div id="dropzone" class="border-2 border-dashed border-apple-borderLight dark:border-apple-borderDark hover:border-apple-blue dark:hover:border-apple-blue transition-all rounded-2xl p-8 text-center cursor-pointer bg-black/[0.02] dark:bg-white/[0.02] hover:bg-apple-blue/[0.03] group">
                        <input type="file" id="resume-file" accept=".pdf,.docx" multiple class="hidden" onchange="handleFileSelect(this.files)">
                        <div class="flex flex-col items-center justify-center space-y-3">
                            <div class="p-3 bg-white dark:bg-slate-800 rounded-full shadow-sm border border-black/5 dark:border-white/10 text-apple-greyText group-hover:text-apple-blue transition-colors">
                                <svg class="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M9 13h6m-3-3v6m5 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
                                </svg>
                            </div>
                            <div class="text-sm font-medium text-apple-darkText dark:text-slate-200">
                                <span class="text-apple-blue font-semibold hover:underline">Choose files</span> or drag & drop resumes
                            </div>
                            <p class="text-xs text-apple-greyText">Batch upload up to 10 PDF or DOCX files</p>
                        </div>
                    </div>

                    <!-- Selected Files List Container -->
                    <div id="files-container" class="hidden space-y-2 max-h-40 overflow-y-auto pr-1">
                        <!-- JS Inject File Items -->
                    </div>
                </div>
            </div>

            <!-- Job Description Card -->
            <div class="apple-card p-8 flex flex-col justify-between space-y-5 transition-all duration-300 hover:shadow-[0_12px_40px_rgba(0,0,0,0.06)] dark:hover:shadow-[0_12px_40px_rgba(0,0,0,0.5)]">
                <div class="space-y-5">
                    <div class="flex items-center justify-between">
                        <div class="flex items-center space-x-2">
                            <div class="p-2 bg-apple-mint/10 rounded-xl text-apple-mint dark:text-apple-mintDark">
                                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"/>
                                </svg>
                            </div>
                            <h2 class="text-base font-semibold text-apple-darkText dark:text-white">Target Job Requirements</h2>
                        </div>
                        <span class="text-[11px] font-semibold tracking-wider text-apple-greyText uppercase bg-black/5 dark:bg-white/10 px-2.5 py-1 rounded-full">REQUIREMENTS MATRIX</span>
                    </div>

                    <textarea id="jd-text" rows="6" class="w-full bg-black/[0.03] dark:bg-white/[0.04] border border-black/10 dark:border-white/10 rounded-2xl p-4 text-xs font-mono text-apple-darkText dark:text-slate-200 focus:outline-none focus:border-apple-blue focus:ring-1 focus:ring-apple-blue transition-all leading-relaxed resize-none">{DEFAULT_JD_TEXT}</textarea>
                </div>

                <!-- Apple Blue Action Button -->
                <button id="submit-btn" onclick="submitParseJob()" class="w-full py-3.5 px-8 rounded-full font-semibold text-white bg-apple-blue hover:bg-apple-blueHover transition-all transform active:scale-95 shadow-md shadow-apple-blue/20 flex items-center justify-center space-x-2">
                    <span id="btn-text">Run Grounded Analysis</span>
                    <svg id="btn-spinner" class="hidden animate-spin h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                    </svg>
                </button>
            </div>

        </div>

        <!-- Error Notification Banner -->
        <div id="error-banner" class="hidden p-5 rounded-2xl bg-red-500/10 border border-red-500/20 text-red-600 dark:text-red-400 flex items-start space-x-3 shadow-lg">
            <svg class="w-5 h-5 text-red-500 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
            </svg>
            <div class="flex-1">
                <h3 class="font-bold text-xs uppercase tracking-wider">Analysis Alert</h3>
                <p id="error-message" class="text-xs font-mono mt-1">NO_TEXT_LAYER_DETECTED</p>
            </div>
        </div>

        <!-- Results Section -->
        <div id="results-section" class="hidden space-y-10">
            
            <!-- Candidate Leaderboard / Comparison Section -->
            <div class="apple-card p-8 space-y-6">
                <div class="flex items-center justify-between">
                    <div class="flex items-center space-x-2">
                        <div class="p-2 bg-apple-blue/10 rounded-xl text-apple-blue">
                            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"/>
                            </svg>
                        </div>
                        <h2 class="text-xl font-extrabold text-apple-darkText dark:text-white">Candidate Leaderboard & Comparison</h2>
                    </div>
                    <span id="leaderboard-count" class="text-xs font-semibold text-apple-greyText">Ranked by Overall JD Fit Score</span>
                </div>

                <!-- Leaderboard Cards Container -->
                <div id="leaderboard-grid" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                    <!-- JS Inject Candidate Leaderboard Cards -->
                </div>
            </div>

            <!-- Active Selected Candidate Detail Panel -->
            <div id="candidate-detail-panel" class="space-y-10">
                <!-- Overall Fit Score Hero Card -->
                <div class="apple-card p-8 sm:p-10 border-l-4 border-l-apple-blue flex flex-col md:flex-row items-center justify-between gap-8">
                    <div class="space-y-2 text-center md:text-left">
                        <p class="text-xs font-bold tracking-widest text-apple-blue uppercase">Selected Candidate Analysis</p>
                        <h2 id="res-candidate-name" class="text-3xl font-extrabold text-apple-darkText dark:text-white">Alex Mercer</h2>
                        <div id="res-source-file-pill" class="inline-block text-xs text-apple-greyText font-mono bg-black/5 dark:bg-white/10 px-3 py-1 rounded-full">
                            source: resume.pdf
                        </div>
                    </div>

                    <div class="flex items-center space-x-6 bg-black/[0.02] dark:bg-white/[0.03] p-5 rounded-2xl border border-black/5 dark:border-white/5">
                        <div class="text-right">
                            <div class="text-xs font-semibold text-apple-greyText uppercase tracking-wider mb-1">Overall JD Fit Score</div>
                            <div id="res-fit-score" class="text-5xl font-extrabold text-apple-darkText dark:text-white tracking-tight font-mono">100.0%</div>
                        </div>
                        <div class="w-28 h-3 bg-black/10 dark:bg-white/10 rounded-full overflow-hidden p-0.5 border border-black/5 dark:border-white/5">
                            <div id="res-score-bar" class="h-full bg-apple-blue rounded-full transition-all duration-1000" style="width: 100%;"></div>
                        </div>
                    </div>
                </div>

                <!-- Fit Report Matrix -->
                <div class="apple-card p-8 space-y-6">
                    <div class="flex items-center justify-between">
                        <div class="flex items-center space-x-2">
                            <div class="p-2 bg-apple-amber/10 rounded-xl text-apple-amber dark:text-apple-amberDark">
                                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/>
                                </svg>
                            </div>
                            <h3 class="text-lg font-bold text-apple-darkText dark:text-white">Itemized Requirements Fit Report</h3>
                        </div>
                        <span class="text-xs font-medium text-apple-greyText">Evidence Grounded</span>
                    </div>

                    <div class="overflow-x-auto rounded-xl border border-black/5 dark:border-white/10">
                        <table class="w-full text-left text-xs">
                            <thead class="bg-black/[0.03] dark:bg-white/[0.04] text-apple-greyText font-bold uppercase tracking-wider border-b border-black/5 dark:border-white/10">
                                <tr>
                                    <th class="py-3.5 px-4 w-1/3">Target Requirement</th>
                                    <th class="py-3.5 px-4 w-28 text-center">Match Status</th>
                                    <th class="py-3.5 px-4 w-20 text-center">Confidence</th>
                                    <th class="py-3.5 px-4">Grounded Explanation & Citation Ref</th>
                                </tr>
                            </thead>
                            <tbody id="fit-report-body" class="divide-y divide-black/5 dark:divide-white/5 bg-transparent">
                                <!-- JS Inject -->
                            </tbody>
                        </table>
                    </div>
                </div>

                <!-- 10-Field Evidence Gallery -->
                <div class="space-y-6">
                    <div class="flex items-center justify-between">
                        <div class="flex items-center space-x-2">
                            <div class="p-2 bg-apple-mint/10 rounded-xl text-apple-mint dark:text-apple-mintDark">
                                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z"/>
                                </svg>
                            </div>
                            <h3 class="text-lg font-bold text-apple-darkText dark:text-white">10-Field Evidence Gallery</h3>
                        </div>
                        <span class="text-xs font-semibold text-apple-greyText">Fixed Field Schema</span>
                    </div>

                    <div id="fields-grid" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                        <!-- JS Inject 10 Modular Tiles -->
                    </div>
                </div>
            </div>

        </div>

    </main>

    <!-- JavaScript Logic -->
    <script>
        let selectedFiles = [];
        let parsedProfiles = [];
        let activeCandidateIndex = 0;

        // Drag & Drop Setup
        const dropzone = document.getElementById('dropzone');
        const fileInput = document.getElementById('resume-file');

        dropzone.addEventListener('click', () => fileInput.click());
        dropzone.addEventListener('dragover', (e) => {{ e.preventDefault(); dropzone.classList.add('border-apple-blue', 'bg-apple-blue/[0.04]'); }});
        dropzone.addEventListener('dragleave', () => {{ dropzone.classList.remove('border-apple-blue', 'bg-apple-blue/[0.04]'); }});
        dropzone.addEventListener('drop', (e) => {{
            e.preventDefault();
            dropzone.classList.remove('border-apple-blue', 'bg-apple-blue/[0.04]');
            if (e.dataTransfer.files.length) {{
                handleFileSelect(e.dataTransfer.files);
            }}
        }});

        function handleFileSelect(files) {{
            if (!files.length) return;
            const newFiles = Array.from(files);
            
            if (selectedFiles.length + newFiles.length > 10) {{
                showError("Maximum batch limit is 10 resumes. Please select up to 10 files.");
                return;
            }}

            selectedFiles = [...selectedFiles, ...newFiles].slice(0, 10);
            updateFileContainer();
        }}

        function removeFile(index) {{
            selectedFiles.splice(index, 1);
            updateFileContainer();
        }}

        function updateFileContainer() {{
            const container = document.getElementById('files-container');
            const pill = document.getElementById('batch-counter-pill');
            pill.innerText = `${{selectedFiles.length}} / 10 SELECTED`;

            if (selectedFiles.length === 0) {{
                container.classList.add('hidden');
                container.innerHTML = '';
                return;
            }}

            container.innerHTML = '';
            selectedFiles.forEach((file, idx) => {{
                const div = document.createElement('div');
                div.className = "p-2.5 bg-apple-blue/5 border border-apple-blue/20 rounded-xl flex items-center justify-between text-xs";
                div.innerHTML = `
                    <div class="flex items-center space-x-2 truncate">
                        <svg class="w-4 h-4 text-apple-blue flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
                        </svg>
                        <span class="font-medium text-apple-darkText dark:text-white truncate">${{escapeHtml(file.name)}}</span>
                        <span class="text-[10px] text-apple-greyText">(${{(file.size / 1024).toFixed(1)}} KB)</span>
                    </div>
                    <button onclick="removeFile(${{idx}})" class="text-apple-greyText hover:text-red-500 p-1">
                        <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
                        </svg>
                    </button>
                `;
                container.appendChild(div);
            }});
            container.classList.remove('hidden');
        }}

        async function submitParseJob() {{
            const errorBanner = document.getElementById('error-banner');
            const resultsSection = document.getElementById('results-section');
            const submitBtn = document.getElementById('submit-btn');
            const btnText = document.getElementById('btn-text');
            const btnSpinner = document.getElementById('btn-spinner');
            const jdText = document.getElementById('jd-text').value;

            errorBanner.classList.add('hidden');
            
            if (!selectedFiles.length) {{
                showError("Please select or drop at least one PDF or DOCX resume file (up to 10).");
                return;
            }}

            if (!jdText.trim()) {{
                showError("Please provide target job description requirements.");
                return;
            }}

            // Start Loading UI State
            submitBtn.disabled = true;
            btnText.innerText = `Analyzing ${{selectedFiles.length}} Resume(s)...`;
            btnSpinner.classList.remove('hidden');

            const formData = new FormData();
            selectedFiles.forEach(f => formData.append('files', f));
            formData.append('jd_text', jdText);

            try {{
                const response = await fetch('/api/parse', {{
                    method: 'POST',
                    body: formData
                }});

                const data = await response.json();

                if (!response.ok) {{
                    throw new Error(data.detail || "Error processing documents.");
                }}

                parsedProfiles = Array.isArray(data) ? data : [data];
                activeCandidateIndex = 0;

                renderLeaderboard();
                renderSelectedCandidate(activeCandidateIndex);

                resultsSection.classList.remove('hidden');
                resultsSection.scrollIntoView({{ behavior: 'smooth' }});

            }} catch (err) {{
                showError(err.message);
                resultsSection.classList.add('hidden');
            }} finally {{
                submitBtn.disabled = false;
                btnText.innerText = "Run Grounded Analysis";
                btnSpinner.classList.add('hidden');
            }}
        }}

        function showError(msg) {{
            const errorBanner = document.getElementById('error-banner');
            const errorMsg = document.getElementById('error-message');
            errorMsg.innerText = msg;
            errorBanner.classList.remove('hidden');
        }}

        function renderLeaderboard() {{
            const grid = document.getElementById('leaderboard-grid');
            const countLabel = document.getElementById('leaderboard-count');
            countLabel.innerText = `${{parsedProfiles.length}} Candidate(s) Ranked by Fit Score`;
            grid.innerHTML = '';

            parsedProfiles.forEach((profile, idx) => {{
                const nameField = profile.fields.find(f => f.field_id === "NAME-01");
                const candidateName = (nameField && nameField.status === "FOUND") ? nameField.value : `Candidate #${{idx + 1}}`;
                const isSelected = idx === activeCandidateIndex;

                let borderClass = isSelected ? "border-2 border-apple-blue bg-apple-blue/[0.04]" : "hover:border-apple-blue/50 cursor-pointer";
                let rankColor = idx === 0 ? "bg-amber-400 text-slate-950 font-bold" : idx === 1 ? "bg-slate-300 text-slate-900 font-bold" : "bg-black/10 dark:bg-white/10 text-apple-greyText";

                const card = document.createElement('div');
                card.className = `apple-card p-5 transition-all duration-200 flex flex-col justify-between space-y-3 ${{borderClass}}`;
                card.onclick = () => {{
                    activeCandidateIndex = idx;
                    renderLeaderboard();
                    renderSelectedCandidate(idx);
                }};

                card.innerHTML = `
                    <div class="flex items-center justify-between">
                        <span class="text-[10px] px-2.5 py-0.5 rounded-full uppercase tracking-wider ${{rankColor}}">
                            Rank #${{idx + 1}}
                        </span>
                        <span class="text-xs font-bold font-mono text-apple-blue">${{profile.fit_score}}% FIT</span>
                    </div>
                    <div>
                        <h4 class="text-sm font-extrabold text-apple-darkText dark:text-white truncate">${{escapeHtml(candidateName)}}</h4>
                        <p class="text-[11px] text-apple-greyText font-mono truncate mt-0.5">${{escapeHtml(profile.source_file)}}</p>
                    </div>
                    <div class="text-[11px] font-semibold text-apple-blue flex items-center justify-between pt-1 border-t border-black/5 dark:border-white/5">
                        <span>${{isSelected ? "Active Profile" : "Click to inspect details"}}</span>
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"/>
                        </svg>
                    </div>
                `;
                grid.appendChild(card);
            }});
        }}

        function renderSelectedCandidate(idx) {{
            if (!parsedProfiles.length || idx < 0 || idx >= parsedProfiles.length) return;
            const profile = parsedProfiles[idx];

            const nameField = profile.fields.find(f => f.field_id === "NAME-01");
            const name = (nameField && nameField.status === "FOUND") ? nameField.value : "Candidate Profile";
            document.getElementById('res-candidate-name').innerText = name;
            document.getElementById('res-source-file-pill').innerText = "source: " + profile.source_file;
            document.getElementById('res-fit-score').innerText = profile.fit_score + "%";
            document.getElementById('res-score-bar').style.width = profile.fit_score + "%";

            // Fit Report Table
            const fitBody = document.getElementById('fit-report-body');
            fitBody.innerHTML = '';
            profile.fit_report.forEach(item => {{
                let badgeClass = "bg-apple-mint/10 text-apple-mint dark:text-apple-mintDark border-apple-mint/20";
                if (item.match_status === "MISSING") badgeClass = "bg-apple-greyText/10 text-apple-greyText border-apple-greyText/20";
                else if (item.match_status === "PARTIAL") badgeClass = "bg-apple-amber/10 text-apple-amber dark:text-apple-amberDark border-apple-amber/20";

                const tr = document.createElement('tr');
                tr.className = "hover:bg-black/[0.02] dark:hover:bg-white/[0.02] transition-colors";
                tr.innerHTML = `
                    <td class="py-3.5 px-4 font-semibold text-apple-darkText dark:text-slate-100">${{escapeHtml(item.requirement)}}</td>
                    <td class="py-3.5 px-4 text-center">
                        <span class="inline-block px-2.5 py-0.5 text-[10px] font-extrabold rounded-full border ${{badgeClass}} uppercase tracking-wider">
                            ${{item.match_status}}
                        </span>
                    </td>
                    <td class="py-3.5 px-4 text-center font-mono text-apple-greyText">${{Math.round(item.confidence * 100)}}%</td>
                    <td class="py-3.5 px-4 text-apple-darkText dark:text-slate-200">
                        <div>${{escapeHtml(item.explanation)}}</div>
                        ${{item.evidence_ref ? `<div class="text-[11px] text-apple-blue font-mono mt-1 font-semibold">Ref: ${{escapeHtml(item.evidence_ref)}}</div>` : ''}}
                    </td>
                `;
                fitBody.appendChild(tr);
            }});

            // 10 Fields Grid
            const fieldsGrid = document.getElementById('fields-grid');
            fieldsGrid.innerHTML = '';
            profile.fields.forEach(f => {{
                let statusBadge = "bg-apple-mint/10 text-apple-mint dark:text-apple-mintDark border-apple-mint/20";
                if (f.status === "NOT_FOUND") statusBadge = "bg-apple-greyText/10 text-apple-greyText border-apple-greyText/20";
                else if (f.status === "AMBIGUOUS") statusBadge = "bg-apple-amber/10 text-apple-amber dark:text-apple-amberDark border-apple-amber/20";

                const valDisplay = f.status === "FOUND" ? escapeHtml(f.value || '') : `<span class="text-apple-greyText italic">${{escapeHtml(f.log_reason || 'NOT_FOUND')}}</span>`;
                const evDisplay = f.evidence ? escapeHtml(f.evidence) : 'No raw evidence span captured.';

                const card = document.createElement('div');
                card.className = "apple-card p-6 flex flex-col justify-between space-y-4 hover:shadow-[0_8px_30px_rgba(0,0,0,0.06)] dark:hover:shadow-[0_8px_30px_rgba(0,0,0,0.5)] transition-all";
                card.innerHTML = `
                    <div class="space-y-3">
                        <div class="flex items-center justify-between border-b border-black/5 dark:border-white/5 pb-2.5">
                            <span class="font-mono text-xs font-bold text-apple-blue">${{f.field_id}}</span>
                            <span class="inline-block px-2 py-0.5 text-[9px] font-extrabold rounded-md border ${{statusBadge}} uppercase tracking-wider">
                                ${{f.status}}
                            </span>
                        </div>
                        <div>
                            <p class="text-[10px] font-bold text-apple-greyText uppercase tracking-wider mb-1">${{f.category}}</p>
                            <h4 class="text-xs font-bold text-apple-darkText dark:text-white leading-snug">${{valDisplay}}</h4>
                        </div>
                    </div>
                    <div>
                        <p class="text-[10px] font-bold text-apple-greyText uppercase tracking-wider mb-1">Grounded Raw Evidence</p>
                        <div class="bg-black/[0.03] dark:bg-white/[0.04] p-2.5 rounded-xl border border-black/5 dark:border-white/5 font-mono text-[11px] text-apple-greyText dark:text-slate-300 break-all leading-relaxed">
                            ${{evDisplay}}
                        </div>
                    </div>
                `;
                fieldsGrid.appendChild(card);
            }});
        }}

        function escapeHtml(str) {{
            if (!str) return '';
            return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#039;");
        }}
    </script>
</body>
</html>"""


@app.post("/api/parse", response_model=List[CandidateProfile])
async def parse_resume_api(
    files: List[UploadFile] = File(...),
    jd_text: str = Form(...)
):
    """
    Batch parse uploaded resume documents (up to 10) and evaluate fit against target job description requirements.
    Returns a ranked list of CandidateProfile objects sorted descending by overall fit_score.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No resume files uploaded.")

    if len(files) > 10:
        raise HTTPException(
            status_code=400,
            detail="BATCH_LIMIT_EXCEEDED: Maximum batch limit is 10 resumes per analysis."
        )

    profiles: List[CandidateProfile] = []

    for file in files:
        filename = file.filename or "uploaded_resume.pdf"
        ext = os.path.splitext(filename)[1].lower()

        if ext not in [".pdf", ".docx"]:
            raise HTTPException(
                status_code=400,
                detail=f"UNSUPPORTED_FORMAT: File '{filename}' with extension '{ext}' is not supported. Upload .pdf or .docx documents."
            )

        # Create temporary file safely
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        try:
            raw_text = extract_text_from_file(tmp_path)
            sections = segment_resume_text(raw_text)
            fields = parse_fields(sections, raw_text)
            profile = evaluate_jd_fit(filename, fields, jd_text)
            profiles.append(profile)

        except ExtractionError as ee:
            raise HTTPException(status_code=400, detail=f"Extraction error on '{filename}': {str(ee)}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Processing error on '{filename}': {str(e)}")
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

    # Sort profiles descending by overall fit_score (Ranked Leaderboard)
    profiles.sort(key=lambda p: p.fit_score, reverse=True)
    return profiles
