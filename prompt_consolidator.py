"""
AI Agent Prompt Consolidation System

A system that compares AI Agent prompts (Instructions and Available Tools)
and consolidates them when similarity is high.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import os
from typing import Tuple
from anthropic import Anthropic
from dotenv import load_dotenv

# .envファイルから環境変数を読み込み
load_dotenv()


class ClaudeAPIClient:
    """Handles interactions with Claude API for prompt analysis."""
    
    def __init__(self):
        """Initialize Claude API client."""
        self.client = Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
    
    def analyze_similarity(self, instructions1: str, tools1: str, 
                          instructions2: str, tools2: str) -> Tuple[int, str]:
        """
        Analyze similarity between two AI agent configurations.
        
        Args:
            instructions1: First agent's instructions
            tools1: First agent's available tools
            instructions2: Second agent's instructions
            tools2: Second agent's available tools
            
        Returns:
            Tuple of (similarity_score, analysis_result)
        """
        prompt = f"""
        Compare these two AI agent configurations and provide:
        1. A similarity score from 1-10 (where 10 is very similar)
        2. Analysis of similarities and differences
        
        Agent 1:
        Instructions: {instructions1}
        Available Tools: {tools1}
        
        Agent 2:
        Instructions: {instructions2}
        Available Tools: {tools2}
        
        Format your response as:
        SIMILARITY_SCORE: [number]
        ANALYSIS: [your analysis]
        """
        
        try:
            response = self.client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            content = response.content[0].text
            
            # Parse similarity score
            lines = content.split('\n')
            similarity_score = 1
            analysis = content
            
            for line in lines:
                if line.startswith('SIMILARITY_SCORE:'):
                    try:
                        similarity_score = int(line.split(':')[1].strip())
                    except ValueError:
                        similarity_score = 1
                    break
            
            return similarity_score, analysis
            
        except Exception as e:
            return 1, f"Error analyzing similarity: {str(e)}"
    
    def consolidate_prompts(self, instructions1: str, tools1: str,
                           instructions2: str, tools2: str) -> str:
        """
        Consolidate two similar AI agent configurations into one.
        
        Args:
            instructions1: First agent's instructions
            tools1: First agent's available tools
            instructions2: Second agent's instructions
            tools2: Second agent's available tools
            
        Returns:
            Consolidated prompt configuration
        """
        prompt = f"""
        These two AI agent configurations are similar. Please consolidate them into
        a single, improved configuration that combines the best aspects of both.
        
        Agent 1:
        Instructions: {instructions1}
        Available Tools: {tools1}
        
        Agent 2:
        Instructions: {instructions2}
        Available Tools: {tools2}
        
        Provide the consolidated configuration in this format:
        CONSOLIDATED_INSTRUCTIONS: [improved instructions]
        CONSOLIDATED_TOOLS: [combined tools list]
        RATIONALE: [explanation of changes made]
        """
        
        try:
            response = self.client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return response.content[0].text
            
        except Exception as e:
            return f"Error consolidating prompts: {str(e)}"


class PromptAnalyzer:
    """Handles prompt analysis and consolidation logic."""
    
    def __init__(self, api_client: ClaudeAPIClient):
        """Initialize with Claude API client."""
        self.api_client = api_client
        self.similarity_threshold = 6  # Threshold for high similarity
    
    def process_prompts(self, instructions1: str, tools1: str,
                       instructions2: str, tools2: str) -> dict:
        """
        Process and analyze two AI agent configurations.
        
        Returns:
            Dictionary with analysis results and recommendations
        """
        # Validate inputs
        if not all([instructions1.strip(), tools1.strip(), 
                   instructions2.strip(), tools2.strip()]):
            return {
                'error': 'All fields must be filled',
                'similarity_score': 0,
                'action': 'error'
            }
        
        # Analyze similarity
        similarity_score, analysis = self.api_client.analyze_similarity(
            instructions1, tools1, instructions2, tools2
        )
        
        result = {
            'similarity_score': similarity_score,
            'analysis': analysis,
            'action': 'consolidate' if similarity_score >= self.similarity_threshold else 'no_action'
        }
        
        # Consolidate if similarity is high
        if result['action'] == 'consolidate':
            consolidated = self.api_client.consolidate_prompts(
                instructions1, tools1, instructions2, tools2
            )
            result['consolidated_prompt'] = consolidated
        
        return result


class PromptConsolidatorGUI:
    """GUI interface for the prompt consolidation system."""
    
    def __init__(self, root: tk.Tk, analyzer: PromptAnalyzer):
        """Initialize GUI components."""
        self.root = root
        self.analyzer = analyzer
        self.setup_gui()
    
    def setup_gui(self):
        """Set up the GUI layout."""
        self.root.title("AI Agent Prompt Consolidator")
        self.root.geometry("1000x800")
        
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Agent 1 section
        ttk.Label(main_frame, text="Agent 1", font=('Arial', 12, 'bold')).grid(
            row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 10)
        )
        
        ttk.Label(main_frame, text="Instructions:").grid(
            row=1, column=0, sticky=tk.NW, padx=(0, 10)
        )
        self.instructions1_text = scrolledtext.ScrolledText(
            main_frame, width=50, height=8
        )
        self.instructions1_text.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=(0, 5))
        
        ttk.Label(main_frame, text="Available Tools:").grid(
            row=2, column=0, sticky=tk.NW, padx=(0, 10)
        )
        self.tools1_text = scrolledtext.ScrolledText(
            main_frame, width=50, height=6
        )
        self.tools1_text.grid(row=2, column=1, sticky=(tk.W, tk.E), pady=(0, 20))
        
        # Agent 2 section
        ttk.Label(main_frame, text="Agent 2", font=('Arial', 12, 'bold')).grid(
            row=3, column=0, columnspan=2, sticky=tk.W, pady=(0, 10)
        )
        
        ttk.Label(main_frame, text="Instructions:").grid(
            row=4, column=0, sticky=tk.NW, padx=(0, 10)
        )
        self.instructions2_text = scrolledtext.ScrolledText(
            main_frame, width=50, height=8
        )
        self.instructions2_text.grid(row=4, column=1, sticky=(tk.W, tk.E), pady=(0, 5))
        
        ttk.Label(main_frame, text="Available Tools:").grid(
            row=5, column=0, sticky=tk.NW, padx=(0, 10)
        )
        self.tools2_text = scrolledtext.ScrolledText(
            main_frame, width=50, height=6
        )
        self.tools2_text.grid(row=5, column=1, sticky=(tk.W, tk.E), pady=(0, 20))
        
        # Analyze button
        self.analyze_button = ttk.Button(
            main_frame, text="Analyze Similarity", command=self.analyze_prompts
        )
        self.analyze_button.grid(row=6, column=0, columnspan=2, pady=10)
        
        # Results section
        ttk.Label(main_frame, text="Results", font=('Arial', 12, 'bold')).grid(
            row=7, column=0, columnspan=2, sticky=tk.W, pady=(20, 10)
        )
        
        self.results_text = scrolledtext.ScrolledText(
            main_frame, width=80, height=12, state='disabled'
        )
        self.results_text.grid(row=8, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Configure row weights for resizing
        for i in range(9):
            main_frame.rowconfigure(i, weight=1 if i == 8 else 0)
    
    def analyze_prompts(self):
        """Analyze the input prompts and display results."""
        # Get input values
        instructions1 = self.instructions1_text.get("1.0", tk.END).strip()
        tools1 = self.tools1_text.get("1.0", tk.END).strip()
        instructions2 = self.instructions2_text.get("1.0", tk.END).strip()
        tools2 = self.tools2_text.get("1.0", tk.END).strip()
        
        # Disable button during analysis
        self.analyze_button.config(state='disabled', text='Analyzing...')
        self.root.update()
        
        try:
            # Process prompts
            result = self.analyzer.process_prompts(
                instructions1, tools1, instructions2, tools2
            )
            
            # Display results
            self.display_results(result)
            
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {str(e)}")
        
        finally:
            # Re-enable button
            self.analyze_button.config(state='normal', text='Analyze Similarity')
    
    def display_results(self, result: dict):
        """Display analysis results in the results text area."""
        self.results_text.config(state='normal')
        self.results_text.delete("1.0", tk.END)
        
        if 'error' in result:
            self.results_text.insert(tk.END, f"Error: {result['error']}\n")
        else:
            similarity_score = result['similarity_score']
            self.results_text.insert(tk.END, f"Similarity Score: {similarity_score}/10\n\n")
            
            if result['action'] == 'consolidate':
                self.results_text.insert(tk.END, "🔄 High similarity detected! Consolidating prompts...\n\n")
                if 'consolidated_prompt' in result:
                    self.results_text.insert(tk.END, "Consolidated Configuration:\n")
                    self.results_text.insert(tk.END, "=" * 50 + "\n")
                    self.results_text.insert(tk.END, result['consolidated_prompt'])
            else:
                self.results_text.insert(tk.END, "⏸️ Low similarity - no consolidation needed\n\n")
                self.results_text.insert(tk.END, "Analysis:\n")
                self.results_text.insert(tk.END, "=" * 50 + "\n")
                self.results_text.insert(tk.END, result['analysis'])
        
        self.results_text.config(state='disabled')


class PromptConsolidatorApp:
    """Main application class."""
    
    def __init__(self):
        """Initialize the application."""
        self.root = tk.Tk()
        self.api_client = ClaudeAPIClient()
        self.analyzer = PromptAnalyzer(self.api_client)
        self.gui = PromptConsolidatorGUI(self.root, self.analyzer)
    
    def run(self):
        """Run the application."""
        # Check for API key
        if not os.getenv('ANTHROPIC_API_KEY'):
            messagebox.showwarning(
                "API Key Missing",
                "Please set the ANTHROPIC_API_KEY environment variable"
            )
        
        self.root.mainloop()


def main():
    """Entry point for the application."""
    app = PromptConsolidatorApp()
    app.run()


if __name__ == "__main__":
    main()