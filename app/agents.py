import json
import sys
import re
import traceback
import os
from model_client import chat
from prompt_templates import ORCHESTRATOR_PROMPT, STACK_ANALYSER_PROMPT, EXPERT_PROMPT_TEMPLATE, PROJECT_FILE_SELECTION_PROMPT, PROJECT_STACK_DETERMINATION_PROMPT
from vectorstore import VectorStore
from rag import retrieve_context
from embeddings import embed_text

def parse_json_response(resp: str):
    # Try to find all markdown code blocks
    matches = re.findall(r'```(?:json)?\s*(.*?)\s*```', resp, re.DOTALL)
    merged_json = {}
    
    for json_str in matches:
        try:
            parsed = json.loads(json_str)
            if isinstance(parsed, dict):
                merged_json.update(parsed)
        except json.JSONDecodeError:
            continue
            
    if merged_json and ("stack" in merged_json or "experts" in merged_json or "findings" in merged_json or "selected_files" in merged_json):
        return merged_json

    # Fallback: try to find the largest JSON object in the text
    try:
        start_idx = resp.find('{')
        end_idx = resp.rfind('}')
        if start_idx != -1 and end_idx != -1:
             json_str = resp[start_idx:end_idx+1]
             return json.loads(json_str)
    except Exception:
        pass

    raise ValueError(f"Could not parse JSON from response: {resp}")

class StackAnalyser:
    def analyze(self, code_content: str):
        messages = [
            {"role": "system", "content": STACK_ANALYSER_PROMPT},
            {"role": "user", "content": f"Code/File List to Analyze:\n{code_content}"}
        ]
        resp = chat(messages)
        print(f"DEBUG: Stack Analyser response: {resp}", file=sys.stderr)
        return parse_json_response(resp)

    def select_files_for_stack_analysis(self, file_list: list):
        file_list_str = "\n".join(file_list[:1000]) # Limit to 1000 files
        messages = [
            {"role": "system", "content": PROJECT_FILE_SELECTION_PROMPT},
            {"role": "user", "content": f"Project File Structure:\n{file_list_str}"}
        ]
        resp = chat(messages)
        print(f"DEBUG: Stack Analyser (File Selection) response: {resp}", file=sys.stderr)
        return parse_json_response(resp)

    def determine_stack_and_experts(self, file_contents: dict):
        # Format file contents for the prompt
        context = ""
        for path, content in file_contents.items():
            context += f"--- FILE: {path} ---\n{content[:2000]}\n\n" # Limit content per file

        messages = [
            {"role": "system", "content": PROJECT_STACK_DETERMINATION_PROMPT},
            {"role": "user", "content": f"Selected File Contents:\n{context}"}
        ]
        resp = chat(messages)
        print(f"DEBUG: Stack Analyser (Stack Determination) response: {resp}", file=sys.stderr)
        return parse_json_response(resp)

class DynamicExpert:
    def __init__(self, role: str, store: VectorStore):
        self.role = role
        self.store = store
        self.system_prompt = EXPERT_PROMPT_TEMPLATE.format(role=role)

    def analyze(self, code_content: str, file_path: str = ""):
        # RAG: Retrieve context
        context, _ = retrieve_context(code_content[:1000], self.store) # Use first 1000 chars for query
        
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": f"Retrieved Context (Past Findings):\n{context}\n\nFile: {file_path}\nCode to Analyze:\n{code_content}"}
        ]
        resp = chat(messages)
        print(f"DEBUG: Expert {self.role} response: {resp}", file=sys.stderr)
        return parse_json_response(resp)

class Orchestrator:
    def __init__(self):
        self.stack_analyser = StackAnalyser()
        self.store = VectorStore()

    def run_analysis(self, code_content: str):
        # Single file/snippet analysis
        print("DEBUG: Orchestrator starting single analysis...", file=sys.stderr)
        
        # 1. Identify Stack and Experts
        stack_info = self.stack_analyser.analyze(code_content[:2000]) 
        experts_list = stack_info.get("experts", [])
        detected_stack = stack_info.get("stack", [])
        
        print(f"DEBUG: Detected Stack: {detected_stack}", file=sys.stderr)
        print(f"DEBUG: Recommended Experts: {experts_list}", file=sys.stderr)

        results = {
            "stack": detected_stack,
            "expert_reports": []
        }

        # 2. Spawn Experts and Analyze
        for role in experts_list:
            print(f"DEBUG: Spawning expert: {role}", file=sys.stderr)
            expert = DynamicExpert(role, self.store)
            try:
                report = expert.analyze(code_content)
                results["expert_reports"].append(report)
                self._save_findings(report, role, code_content[:200])
            except Exception as e:
                print(f"ERROR: Expert {role} failed: {e}", file=sys.stderr)
                traceback.print_exc(file=sys.stderr)
                results["expert_reports"].append({"role": role, "error": str(e)})

        return results

    def run_project_analysis(self, project_path: str):
        print(f"DEBUG: Orchestrator starting project analysis for {project_path}...", file=sys.stderr)
        
        # 1. Scan Directory
        file_list = []
        for root, dirs, files in os.walk(project_path):
            for file in files:
                if not file.startswith('.'): # Ignore hidden files
                    # Store relative path for cleaner prompts
                    rel_path = os.path.relpath(os.path.join(root, file), project_path)
                    file_list.append(rel_path)
        
        # 2. Select Files for Stack Analysis
        selection_resp = self.stack_analyser.select_files_for_stack_analysis(file_list)
        selected_files = selection_resp.get("selected_files", [])
        print(f"DEBUG: Selected files for stack analysis: {selected_files}", file=sys.stderr)

        # 3. Read Selected Files
        file_contents = {}
        for rel_path in selected_files:
            full_path = os.path.join(project_path, rel_path)
            try:
                with open(full_path, 'r', errors='ignore') as f:
                    file_contents[rel_path] = f.read()
            except Exception as e:
                print(f"WARN: Could not read selected file {full_path}: {e}", file=sys.stderr)

        # 4. Determine Stack and Experts
        stack_info = self.stack_analyser.determine_stack_and_experts(file_contents)
        experts_map = stack_info.get("experts", {})
        detected_stack = stack_info.get("stack", [])
        
        print(f"DEBUG: Detected Stack: {detected_stack}", file=sys.stderr)
        print(f"DEBUG: Expert Mapping: {experts_map}", file=sys.stderr)

        results = {
            "stack": detected_stack,
            "expert_reports": []
        }

        # 5. Iterate files and dispatch to experts
        # Note: We iterate over ALL files in file_list, checking against the mapping
        for rel_path in file_list:
            full_path = os.path.join(project_path, rel_path)
            
            # Determine which experts should see this file
            relevant_experts = []
            for role, extensions in experts_map.items():
                # extensions can be list of exts or filenames
                if any(rel_path.endswith(ext) or rel_path == ext for ext in extensions):
                    relevant_experts.append(role)
            
            if not relevant_experts:
                continue

            try:
                with open(full_path, 'r', errors='ignore') as f:
                    content = f.read()
            except Exception as e:
                print(f"WARN: Could not read {full_path}: {e}", file=sys.stderr)
                continue

            for role in relevant_experts:
                print(f"DEBUG: Dispatching {rel_path} to {role}", file=sys.stderr)
                expert = DynamicExpert(role, self.store)
                try:
                    report = expert.analyze(content, file_path=rel_path)
                    # Add file path to report for clarity
                    report['file'] = rel_path
                    results["expert_reports"].append(report)
                    self._save_findings(report, role, content[:200])
                except Exception as e:
                    print(f"ERROR: Expert {role} failed on {rel_path}: {e}", file=sys.stderr)
                    traceback.print_exc(file=sys.stderr)
                    results["expert_reports"].append({"role": role, "file": rel_path, "error": str(e)})

        return results

    def _save_findings(self, report, role, snippet):
        findings = report.get("findings", [])
        for finding in findings:
            severity = finding.get("severity", "Medium")
            desc = finding.get("issue", "")
            suggestion = finding.get("suggestion", "")
            
            # Create a summary text for embedding
            finding_text = f"{desc} {suggestion}"
            emb = embed_text(finding_text)
            
            metadata = {
                "severity": severity,
                "finding": desc,
                "suggestion": suggestion,
                "role": role,
                "code_snippet": snippet
            }
            self.store.add(emb, metadata)
            print(f"DEBUG: Saved finding to memory: {desc}", file=sys.stderr)