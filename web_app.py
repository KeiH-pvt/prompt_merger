"""
AI Agent Prompt Consolidation Web Application

WebベースのAI Agent プロンプト統廃合システム
"""

from flask import Flask, render_template, request, jsonify
import os
import json
import glob
import logging
import math
import random
from typing import Tuple, List, Dict
from anthropic import Anthropic
from dotenv import load_dotenv

# .envファイルから環境変数を読み込み
load_dotenv()

# ログ設定
def setup_logging():
    """ログシステムの初期化"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('prompt_consolidator.log'),
            logging.StreamHandler()  # コンソール出力も維持
        ]
    )
    
    # ライブラリのログレベルを調整
    logging.getLogger('anthropic').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)

# ログ初期化
setup_logging()
logger = logging.getLogger(__name__)


class ClaudeAPIClient:
    """Claude APIとの連携を処理するクラス"""
    
    def __init__(self):
        """Claude APIクライアントを初期化"""
        self.client = Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    def clean_json_response(self, content: str) -> str:
        """
        Claudeのレスポンスからマークダウン記法を除去してクリーンなJSONを取得
        
        Args:
            content: Claudeからのレスポンス文字列
            
        Returns:
            クリーンアップされたJSON文字列
        """
        # マークダウンのコードブロック記法を除去
        content = content.strip()
        
        # ```json から始まる場合
        if content.startswith('```json'):
            content = content[7:]  # ```json を除去
        elif content.startswith('```'):
            content = content[3:]  # ``` を除去
        
        # 末尾の ``` を除去
        if content.endswith('```'):
            content = content[:-3]
        
        return content.strip()
    
    def fix_json_string(self, json_str: str) -> str:
        """
        壊れたJSON文字列を修復を試行
        
        Args:
            json_str: 修復対象のJSON文字列
            
        Returns:
            修復されたJSON文字列
        """
        import re
        
        # 一般的な問題を修正
        json_str = json_str.strip()
        
        # 末尾の不完全な文字列を検出・修正
        # 例: "key": "value のような未終了文字列
        lines = json_str.split('\n')
        fixed_lines = []
        
        for i, line in enumerate(lines):
            line = line.rstrip()
            
            # 行末に未終了の引用符がある場合を検出
            if re.search(r':\s*"[^"]*$', line) and not line.endswith('"'):
                self.logger.debug(f"未終了文字列を検出: 行{i+1}: {line}")
                # 引用符を閉じる
                line += '"'
                
            # カンマが不正な位置にある場合の修正
            line = re.sub(r',\s*}', '}', line)  # ,} -> }
            line = re.sub(r',\s*]', ']', line)   # ,] -> ]
            
            fixed_lines.append(line)
        
        return '\n'.join(fixed_lines)
    
    def extract_partial_json(self, content: str, method_name: str) -> dict:
        """
        部分的に壊れたJSONから有効な部分を抽出
        
        Args:
            content: JSON文字列
            method_name: メソッド名（ログ用）
            
        Returns:
            抽出されたJSONオブジェクト（最小限のデータ）
        """
        import json
        import re
        
        self.logger.warning(f"{method_name} - 部分JSON抽出を試行")
        
        # 基本的なスコア抽出を試行
        result = {}
        
        # スコアの抽出
        score_patterns = [
            r'"(?:similarity_score|synergy_score)":\s*(\d+)',
            r'(?:similarity_score|synergy_score).*?(\d+)'
        ]
        
        for pattern in score_patterns:
            match = re.search(pattern, content)
            if match:
                score = int(match.group(1))
                if method_name == "analyze_similarity":
                    result['similarity_score'] = score
                elif method_name == "analyze_synergy":
                    result['synergy_score'] = score
                self.logger.debug(f"{method_name} - スコア抽出成功: {score}")
                break
        
        # 簡単な分析テキストを生成
        result['analysis'] = {
            'overall_assessment': 'JSON解析エラーのため、詳細な分析を表示できません。'
        }
        
        self.logger.info(f"{method_name} - 部分JSON抽出完了: {result}")
        return result
    
    def parse_json_with_logging(self, content: str, method_name: str) -> dict:
        """
        JSONを解析し、失敗時は修復・部分抽出を試行
        
        Args:
            content: JSON文字列
            method_name: 呼び出し元メソッド名（ログ用）
            
        Returns:
            解析されたJSONオブジェクト
            
        Raises:
            json.JSONDecodeError: すべての修復試行が失敗した場合
        """
        import json
        
        try:
            # まずクリーンアップを試行
            cleaned_content = self.clean_json_response(content)
            self.logger.debug(f"{method_name} - 元のレスポンス長: {len(content)} 文字")
            self.logger.debug(f"{method_name} - クリーンアップ後: {len(cleaned_content)} 文字")
            self.logger.debug(f"{method_name} - クリーンアップ後の先頭100文字: {cleaned_content[:100]}")
            
            result = json.loads(cleaned_content)
            self.logger.debug(f"{method_name} - JSON解析成功")
            return result
            
        except json.JSONDecodeError as e:
            self.logger.error(f"{method_name} - 初期JSON解析失敗: {e}")
            self.logger.error(f"{method_name} - エラー位置: 行{e.lineno} 列{e.colno}")
            
            # JSON修復を試行
            try:
                self.logger.info(f"{method_name} - JSON修復を試行中...")
                fixed_content = self.fix_json_string(cleaned_content)
                result = json.loads(fixed_content)
                self.logger.debug(f"{method_name} - JSON修復成功")
                return result
                
            except json.JSONDecodeError as e2:
                self.logger.error(f"{method_name} - JSON修復も失敗: {e2}")
                
                # 部分抽出を試行
                try:
                    result = self.extract_partial_json(content, method_name)
                    self.logger.info(f"{method_name} - 部分抽出成功")
                    return result
                    
                except Exception as e3:
                    self.logger.error(f"{method_name} - 部分抽出も失敗: {e3}")
                    self.logger.error(f"{method_name} - 元のレスポンス: {content[:500]}...")
                    self.logger.error(f"{method_name} - クリーンアップ後: {cleaned_content[:500]}...")
                    raise e  # 元のエラーを再発生
    
    def analyze_similarity(self, instructions1: str, tools1: str, 
                          instructions2: str, tools2: str) -> Tuple[int, str]:
        """
        2つのAIエージェント設定の類似性を分析（JSON mode使用）
        
        Args:
            instructions1: エージェント1の指示
            tools1: エージェント1の利用可能ツール
            instructions2: エージェント2の指示
            tools2: エージェント2の利用可能ツール
            
        Returns:
            類似度スコア(1-10)と分析結果のタプル
        """
        prompt = f"""以下の2つのAIエージェント設定を比較し、類似性を分析してください。

エージェント1:
指示: {instructions1}
利用可能ツール: {tools1}

エージェント2:
指示: {instructions2}
利用可能ツール: {tools2}

以下の観点で分析してください：
1. 機能的類似性（同じような作業をするか）
2. ツールの重複度
3. 指示内容の類似性
4. 対象ユーザー層の重複

必ずJSON形式で回答してください：
{{
  "similarity_score": [1-10の整数],
  "analysis": {{
    "functional_similarity": "機能的類似性の説明",
    "tool_overlap": "ツール重複度の説明", 
    "instruction_similarity": "指示内容類似性の説明",
    "target_audience_overlap": "対象ユーザー重複の説明",
    "overall_assessment": "総合評価"
  }},
  "similarities": ["類似点1", "類似点2", ...],
  "differences": ["相違点1", "相違点2", ...]
}}"""
        
        try:
            response = self.client.messages.create(
                model="claude-3-7-sonnet-20250219",
                max_tokens=1500,
                messages=[{"role": "user", "content": prompt}]
            )
            
            content = response.content[0].text
            
            # JSON解析
            try:
                result = self.parse_json_with_logging(content, "analyze_similarity")
                similarity_score = result.get('similarity_score', 1)
                
                # 分析結果をフォーマット
                analysis_parts = []
                analysis_data = result.get('analysis', {})
                
                if analysis_data:
                    analysis_parts.append("📊 詳細分析:")
                    for key, value in analysis_data.items():
                        key_jp = {
                            'functional_similarity': '機能的類似性',
                            'tool_overlap': 'ツール重複度',
                            'instruction_similarity': '指示内容類似性',
                            'target_audience_overlap': '対象ユーザー重複',
                            'overall_assessment': '総合評価'
                        }.get(key, key)
                        analysis_parts.append(f"• {key_jp}: {value}")
                
                if result.get('similarities'):
                    analysis_parts.append("\n✅ 類似点:")
                    for sim in result['similarities']:
                        analysis_parts.append(f"• {sim}")
                
                if result.get('differences'):
                    analysis_parts.append("\n❌ 相違点:")
                    for diff in result['differences']:
                        analysis_parts.append(f"• {diff}")
                
                formatted_analysis = "\n".join(analysis_parts)
                
                return similarity_score, formatted_analysis
                
            except json.JSONDecodeError as e:
                # JSONパースに失敗した場合のフォールバック（詳細はログに出力済み）
                return 1, f"JSON解析エラー。詳細はサーバーログを確認してください。エラー: {str(e)}"
            
        except Exception as e:
            return 1, f"類似性分析エラー: {str(e)}"
    
    def analyze_synergy(self, instructions1: str, tools1: str,
                       instructions2: str, tools2: str) -> Tuple[int, str]:
        """
        2つのAIエージェント設定のシナジー効果を分析（JSON mode使用）
        
        Args:
            instructions1: エージェント1の指示
            tools1: エージェント1の利用可能ツール
            instructions2: エージェント2の指示
            tools2: エージェント2の利用可能ツール
            
        Returns:
            シナジースコア(1-10)と分析結果のタプル
        """
        prompt = f"""以下の2つのAIエージェント設定を分析し、組み合わせることで相乗効果（シナジー効果）が期待できるかを評価してください。

エージェント1:
指示: {instructions1}
利用可能ツール: {tools1}

エージェント2:
指示: {instructions2}
利用可能ツール: {tools2}

以下の観点で詳細に分析してください：
1. 機能の補完性（互いの弱点を補えるか）
2. ツールの組み合わせ効果（新しい機能を創出できるか）
3. タスクの拡張可能性（より複雑なタスクに対応できるか）
4. 効率性の向上（作業時間や精度が改善されるか）
5. 新しい価値創造の可能性（従来にない価値を生み出せるか）

必ずJSON形式で回答してください：
{{
  "synergy_score": [1-10の整数],
  "analysis": {{
    "complementarity": "機能補完性の分析",
    "tool_combination": "ツール組み合わせ効果",
    "task_expansion": "タスク拡張可能性", 
    "efficiency_improvement": "効率性向上",
    "value_creation": "新価値創造",
    "overall_assessment": "総合評価"
  }},
  "synergy_opportunities": ["機会1", "機会2"],
  "potential_challenges": ["課題1", "課題2"],
  "integration_benefits": ["メリット1", "メリット2"]
}}"""
        
        try:
            response = self.client.messages.create(
                model="claude-3-7-sonnet-20250219",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            content = response.content[0].text
            
            # JSON解析
            try:
                result = self.parse_json_with_logging(content, "analyze_synergy")
                synergy_score = result.get('synergy_score', 1)
                
                # 分析結果をフォーマット
                analysis_parts = []
                analysis_data = result.get('analysis', {})
                
                if analysis_data:
                    analysis_parts.append("⚡ シナジー分析:")
                    for key, value in analysis_data.items():
                        key_jp = {
                            'complementarity': '機能補完性',
                            'tool_combination': 'ツール組み合わせ効果',
                            'task_expansion': 'タスク拡張可能性',
                            'efficiency_improvement': '効率性向上',
                            'value_creation': '新価値創造',
                            'overall_assessment': '総合評価'
                        }.get(key, key)
                        analysis_parts.append(f"• {key_jp}: {value}")
                
                if result.get('synergy_opportunities'):
                    analysis_parts.append("\n🚀 シナジー機会:")
                    for opportunity in result['synergy_opportunities']:
                        analysis_parts.append(f"• {opportunity}")
                
                if result.get('integration_benefits'):
                    analysis_parts.append("\n✨ 統合メリット:")
                    for benefit in result['integration_benefits']:
                        analysis_parts.append(f"• {benefit}")
                
                if result.get('potential_challenges'):
                    analysis_parts.append("\n⚠️ 潜在的課題:")
                    for challenge in result['potential_challenges']:
                        analysis_parts.append(f"• {challenge}")
                
                formatted_analysis = "\n".join(analysis_parts)
                
                return synergy_score, formatted_analysis
                
            except json.JSONDecodeError as e:
                # JSONパースに失敗した場合のフォールバック（詳細はログに出力済み）
                return 1, f"JSON解析エラー。詳細はサーバーログを確認してください。エラー: {str(e)}"
            
        except Exception as e:
            return 1, f"シナジー分析エラー: {str(e)}"
    
    def consolidate_prompts(self, instructions1: str, tools1: str,
                           instructions2: str, tools2: str) -> str:
        """
        類似する2つのAIエージェント設定を統合
        
        Args:
            instructions1: エージェント1の指示
            tools1: エージェント1の利用可能ツール
            instructions2: エージェント2の指示
            tools2: エージェント2の利用可能ツール
            
        Returns:
            統合されたプロンプト設定
        """
        prompt = f"""これらの2つのAIエージェント設定は類似性が高いことが判明しました。両方の優れた部分を組み合わせて、改善された単一の統合設定を作成してください。

エージェント1:
指示: {instructions1}
利用可能ツール: {tools1}

エージェント2:
指示: {instructions2}
利用可能ツール: {tools2}

統合時の要求事項：
1. 両エージェントの強みを保持・強化
2. 重複する機能を効率的に統合
3. 不足している機能があれば補完
4. より明確で一貫性のある指示を作成
5. ツール構成を最適化

必ずJSON形式で回答してください：
{{
  "consolidated_instructions": "統合された改善済み指示内容",
  "consolidated_tools": {{
    "Web Search": true/false,
    "Canvas": true/false,
    "4o Image Generation": true/false,
    "Code Interpreter & Data Analysis": true/false
  }},
  "improvements": {{
    "enhanced_capabilities": ["追加・強化された能力1", "追加・強化された能力2", ...],
    "removed_redundancies": ["除去された重複要素1", "除去された重複要素2", ...],
    "optimizations": ["最適化内容1", "最適化内容2", ...]
  }},
  "rationale": "統合の理由と変更内容の詳細説明"
}}"""
        
        try:
            response = self.client.messages.create(
                model="claude-3-7-sonnet-20250219",
                max_tokens=2500,
                messages=[{"role": "user", "content": prompt}]
            )
            
            content = response.content[0].text
            
            # JSON解析とフォーマット
            try:
                result = self.parse_json_with_logging(content, "consolidate_prompts")
                
                # 統合結果をフォーマット
                formatted_parts = []
                
                # 統合された指示
                if result.get('consolidated_instructions'):
                    formatted_parts.append("📋 統合された指示:")
                    formatted_parts.append(result['consolidated_instructions'])
                
                # 統合されたツール
                if result.get('consolidated_tools'):
                    formatted_parts.append("\n🛠️ 統合されたツール:")
                    tools = result['consolidated_tools']
                    active_tools = [tool for tool, enabled in tools.items() if enabled]
                    formatted_parts.append(f"• {', '.join(active_tools)}")
                
                # 改善内容
                improvements = result.get('improvements', {})
                if improvements.get('enhanced_capabilities'):
                    formatted_parts.append("\n✨ 強化された能力:")
                    for capability in improvements['enhanced_capabilities']:
                        formatted_parts.append(f"• {capability}")
                
                if improvements.get('removed_redundancies'):
                    formatted_parts.append("\n🗑️ 除去された重複:")
                    for redundancy in improvements['removed_redundancies']:
                        formatted_parts.append(f"• {redundancy}")
                
                if improvements.get('optimizations'):
                    formatted_parts.append("\n⚡ 最適化内容:")
                    for optimization in improvements['optimizations']:
                        formatted_parts.append(f"• {optimization}")
                
                # 理由
                if result.get('rationale'):
                    formatted_parts.append("\n💡 統合の理由:")
                    formatted_parts.append(result['rationale'])
                
                return "\n".join(formatted_parts)
                
            except json.JSONDecodeError as e:
                # JSONパースに失敗した場合のフォールバック（詳細はログに出力済み）
                return f"JSON解析エラー。詳細はサーバーログを確認してください。エラー: {str(e)}"
            
        except Exception as e:
            return f"プロンプト統合エラー: {str(e)}"
    
    def create_synergized_prompt(self, instructions1: str, tools1: str,
                                instructions2: str, tools2: str) -> str:
        """
        シナジー効果を活用した統合プロンプトを作成（JSON mode使用）
        
        Args:
            instructions1: エージェント1の指示
            tools1: エージェント1の利用可能ツール
            instructions2: エージェント2の指示
            tools2: エージェント2の利用可能ツール
            
        Returns:
            シナジー効果を活用した統合プロンプト
        """
        prompt = f"""以下の2つのAIエージェント設定に高いシナジー効果が認められました。これらを組み合わせて、両者の能力を大幅に超える革新的な統合エージェントを設計してください。

エージェント1:
指示: {instructions1}
利用可能ツール: {tools1}

エージェント2:
指示: {instructions2}
利用可能ツール: {tools2}

シナジー統合の要求事項：
1. 両エージェントの強みを最大化し、弱点を相互補完
2. ツールの組み合わせによる新機能創出
3. より包括的で高度なソリューション提供
4. 統合前のプロンプトよりも洗練され、構造化された高品質なプロンプト作成

**重要**：「synergized_instructions」は以下の要素を含む、プロフェッショナルなGPTs向けプロンプトとして作成してください：
- 明確な役割定義と専門性
- 体系的な動作手順（段階的プロセス）
- 具体的な出力形式
- 特別な配慮事項や制約条件
- 統合前の2つのエージェントの機能を効果的に融合した内容

必ずJSON形式で回答してください：
{{
  "synergized_instructions": "両エージェントを統合した、洗練された構造化プロンプト（詳細で高品質）",
  "synergized_tools": {{
    "Web Search": true/false,
    "Canvas": true/false,
    "4o Image Generation": true/false,
    "Code Interpreter & Data Analysis": true/false
  }},
  "enhanced_capabilities": {{
    "new_abilities": ["新能力1", "新能力2"],
    "amplified_strengths": ["強化能力1", "強化能力2"],
    "novel_combinations": ["革新機能1", "革新機能2"]
  }},
  "synergy_benefits": {{
    "efficiency_gains": ["効率向上1", "効率向上2"],
    "quality_improvements": ["品質向上1", "品質向上2"],
    "innovation_opportunities": ["機会1", "機会2"]
  }},
  "transformation_impact": "統合による変革的影響"
}}"""
        
        try:
            response = self.client.messages.create(
                model="claude-3-7-sonnet-20250219",
                max_tokens=3000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            content = response.content[0].text
            
            # JSON解析とフォーマット
            try:
                result = self.parse_json_with_logging(content, "create_synergized_prompt")
                
                # シナジー統合結果をフォーマット
                formatted_parts = []
                
                # シナジー統合指示（メイン）
                if result.get('synergized_instructions'):
                    formatted_parts.append("🚀 シナジー統合指示:")
                    formatted_parts.append("=" * 50)
                    formatted_parts.append(result['synergized_instructions'])
                    formatted_parts.append("=" * 50)
                
                # 統合されたツール
                if result.get('synergized_tools'):
                    formatted_parts.append("\n⚡ 統合ツール構成:")
                    tools = result['synergized_tools']
                    active_tools = [tool for tool, enabled in tools.items() if enabled]
                    formatted_parts.append(f"• {', '.join(active_tools)}")
                
                # 簡素化された能力項目
                capabilities = result.get('enhanced_capabilities', {})
                if capabilities:
                    formatted_parts.append("\n✨ 新規獲得能力:")
                    for ability in capabilities.get('new_abilities', []):
                        formatted_parts.append(f"• {ability}")
                
                # 簡素化されたシナジー効果
                benefits = result.get('synergy_benefits', {})
                if benefits:
                    if benefits.get('efficiency_gains'):
                        formatted_parts.append("\n⚡ 効率向上:")
                        formatted_parts.append(f"• {', '.join(benefits['efficiency_gains'])}")
                    
                    if benefits.get('quality_improvements'):
                        formatted_parts.append("\n🎯 品質向上:")
                        formatted_parts.append(f"• {', '.join(benefits['quality_improvements'])}")
                    
                    if benefits.get('innovation_opportunities'):
                        formatted_parts.append("\n💡 イノベーション機会:")
                        formatted_parts.append(f"• {', '.join(benefits['innovation_opportunities'])}")
                
                # 変革的影響
                if result.get('transformation_impact'):
                    formatted_parts.append("\n🌟 変革的影響:")
                    formatted_parts.append(result['transformation_impact'])
                
                return "\n".join(formatted_parts)
                
            except json.JSONDecodeError as e:
                # JSONパースに失敗した場合のフォールバック（詳細はログに出力済み）
                return f"JSON解析エラー。詳細はサーバーログを確認してください。エラー: {str(e)}"
            
        except Exception as e:
            return f"シナジープロンプト作成エラー: {str(e)}"


class GPTsDataManager:
    """GPTsデータの管理を行うクラス"""
    
    def __init__(self, data_dir: str = "contents/gpts"):
        """GPTsデータディレクトリで初期化"""
        self.data_dir = data_dir
        self.gpts_data = self.load_gpts_data()
    
    def load_gpts_data(self) -> List[Dict]:
        """GPTsのJSONファイルを読み込み"""
        gpts_data = []
        json_files = glob.glob(os.path.join(self.data_dir, "*.json"))
        
        for file_path in json_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # ファイル名をIDとして追加
                    data['id'] = os.path.splitext(os.path.basename(file_path))[0]
                    # 3次元球面座標を生成
                    x, y, z = self.generate_sphere_coordinates(data['id'])
                    data['x'] = x
                    data['y'] = y
                    data['z'] = z
                    gpts_data.append(data)
            except Exception as e:
                logger.error(f"GPTsファイル読み込みエラー {file_path}: {e}")
        
        return gpts_data
    
    def generate_sphere_coordinates(self, gpt_id: str, radius: float = 150.0) -> Tuple[float, float, float]:
        """
        GPT IDに基づいて3次元球面上の座標を生成
        
        Args:
            gpt_id: GPTの一意識別子
            radius: 球面の半径（デフォルト: 150.0）
            
        Returns:
            (x, y, z)の3次元座標タプル
        """
        # GPT IDからシード値を生成（一貫性のある座標のため）
        import hashlib
        hash_obj = hashlib.md5(gpt_id.encode())
        hash_int = int(hash_obj.hexdigest(), 16)
        
        # シード値を使用してランダム性を制御
        random.seed(hash_int)
        
        # 球面上の均等分布を得るための極座標を生成
        # φ (phi): 方位角 [0, 2π]
        # θ (theta): 極角 [0, π]
        
        # 均等分布のためのランダム値生成
        u = random.random()  # [0, 1)
        v = random.random()  # [0, 1)
        
        # 球面上の均等分布を実現する変換
        theta = math.acos(2 * u - 1)  # 極角: [0, π]
        phi = 2 * math.pi * v         # 方位角: [0, 2π]
        
        # 球面座標をデカルト座標に変換
        x = radius * math.sin(theta) * math.cos(phi)
        y = radius * math.sin(theta) * math.sin(phi) 
        z = radius * math.cos(theta)
        
        # シード値をリセット（他の処理への影響を避ける）
        random.seed()
        
        logger.debug(f"GPT '{gpt_id}' の3D座標: ({x:.2f}, {y:.2f}, {z:.2f})")
        
        return round(x, 2), round(y, 2), round(z, 2)
    
    def get_gpt_by_id(self, gpt_id: str) -> Dict:
        """IDでGPTsデータを取得"""
        for gpt in self.gpts_data:
            if gpt['id'] == gpt_id:
                return gpt
        return None
    
    def get_all_gpts(self) -> List[Dict]:
        """すべてのGPTsデータを取得"""
        return self.gpts_data


class PromptAnalyzer:
    """プロンプト分析と統合ロジックを処理するクラス"""
    
    def __init__(self, api_client: ClaudeAPIClient):
        """Claude APIクライアントで初期化"""
        self.api_client = api_client
        self.similarity_threshold = 6  # 高類似性の閾値
    
    def process_prompts(self, instructions1: str, tools1: str,
                       instructions2: str, tools2: str) -> dict:
        """
        2つのAIエージェント設定を処理・分析
        
        Returns:
            分析結果と推奨事項を含む辞書
        """
        # 入力値の検証
        if not all([instructions1.strip(), tools1.strip(), 
                   instructions2.strip(), tools2.strip()]):
            return {
                'error': 'すべてのフィールドを入力してください',
                'similarity_score': 0,
                'action': 'error'
            }
        
        # 類似性分析
        similarity_score, analysis = self.api_client.analyze_similarity(
            instructions1, tools1, instructions2, tools2
        )
        
        result = {
            'similarity_score': similarity_score,
            'analysis': analysis,
            'action': 'consolidate' if similarity_score >= self.similarity_threshold else 'no_action'
        }
        
        # 類似性が高い場合は統合
        if result['action'] == 'consolidate':
            consolidated = self.api_client.consolidate_prompts(
                instructions1, tools1, instructions2, tools2
            )
            result['consolidated_prompt'] = consolidated
        
        return result
    
    def process_synergy(self, instructions1: str, tools1: str,
                       instructions2: str, tools2: str) -> dict:
        """
        2つのAIエージェント設定のシナジー分析を処理
        
        Returns:
            シナジー分析結果と推奨事項を含む辞書
        """
        # 入力値の検証
        if not all([instructions1.strip(), tools1.strip(), 
                   instructions2.strip(), tools2.strip()]):
            return {
                'error': 'すべてのフィールドを入力してください',
                'synergy_score': 0,
                'action': 'error'
            }
        
        # シナジー分析
        synergy_score, analysis = self.api_client.analyze_synergy(
            instructions1, tools1, instructions2, tools2
        )
        
        result = {
            'synergy_score': synergy_score,
            'analysis': analysis,
            'action': 'synergize' if synergy_score >= 6 else 'no_synergy'
        }
        
        # シナジー効果が高い場合は統合プロンプト作成
        if result['action'] == 'synergize':
            synergized_prompt = self.api_client.create_synergized_prompt(
                instructions1, tools1, instructions2, tools2
            )
            result['synergized_prompt'] = synergized_prompt
        
        return result


# Flaskアプリケーション
app = Flask(__name__)

# グローバル変数
api_client = None
analyzer = None
gpts_manager = None

def initialize_app():
    """アプリケーションの初期化"""
    global api_client, analyzer, gpts_manager
    api_client = ClaudeAPIClient()
    analyzer = PromptAnalyzer(api_client)
    gpts_manager = GPTsDataManager()

@app.route('/')
def index():
    """メインページ"""
    return render_template('index.html')

def get_selected_tools(tools_data):
    """選択されたツールをリストから文字列に変換"""
    if isinstance(tools_data, list):
        return ', '.join(tools_data)
    return tools_data

@app.route('/analyze', methods=['POST'])
def analyze_prompts():
    """プロンプト分析エンドポイント"""
    try:
        data = request.json
        
        instructions1 = data.get('instructions1', '').strip()
        tools1 = get_selected_tools(data.get('tools1', []))
        instructions2 = data.get('instructions2', '').strip()
        tools2 = get_selected_tools(data.get('tools2', []))
        
        # プロンプト処理
        result = analyzer.process_prompts(
            instructions1, tools1, instructions2, tools2
        )
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            'error': f'分析中にエラーが発生しました: {str(e)}',
            'similarity_score': 0,
            'action': 'error'
        }), 500

@app.route('/synergy', methods=['POST'])
def synergy_analysis():
    """シナジー分析エンドポイント"""
    try:
        data = request.json
        
        instructions1 = data.get('instructions1', '').strip()
        tools1 = get_selected_tools(data.get('tools1', []))
        instructions2 = data.get('instructions2', '').strip()
        tools2 = get_selected_tools(data.get('tools2', []))
        
        # シナジー分析処理
        result = analyzer.process_synergy(
            instructions1, tools1, instructions2, tools2
        )
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            'error': f'シナジー分析中にエラーが発生しました: {str(e)}',
            'synergy_score': 0,
            'action': 'error'
        }), 500

@app.route('/api/gpts')
def get_gpts():
    """GPTsデータを取得するエンドポイント"""
    try:
        gpts_data = gpts_manager.get_all_gpts()
        return jsonify({
            'success': True,
            'data': gpts_data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/gpts/<gpt_id>')
def get_gpt_detail(gpt_id):
    """特定のGPTデータを取得するエンドポイント"""
    try:
        gpt_data = gpts_manager.get_gpt_by_id(gpt_id)
        if gpt_data:
            return jsonify({
                'success': True,
                'data': gpt_data
            })
        else:
            return jsonify({
                'success': False,
                'error': 'GPT not found'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/health')
def health_check():
    """ヘルスチェックエンドポイント"""
    api_key_set = bool(os.getenv('ANTHROPIC_API_KEY'))
    return jsonify({
        'status': 'healthy' if api_key_set else 'warning',
        'api_key_configured': api_key_set
    })

def create_app():
    """アプリケーションファクトリ"""
    initialize_app()
    
    # APIキーチェック
    if not os.getenv('ANTHROPIC_API_KEY'):
        logger.warning("ANTHROPIC_API_KEY環境変数が設定されていません")
        logger.warning(".envファイルにAPIキーを設定してください")
    
    return app

if __name__ == '__main__':
    app = create_app()
    logger.info("AI Agent Prompt Consolidator を開始中...")
    logger.info("ブラウザで http://localhost:5000 にアクセスしてください")
    app.run(debug=True, host='0.0.0.0', port=5000)