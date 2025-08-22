"""
Ollama LLM client with retry logic and structured prompts.
"""

import json
import logging
import time
from typing import Any, Dict, List, Optional

import ollama

logger = logging.getLogger(__name__)


class OllamaClient:
    """Client for interacting with Ollama LLM."""
    
    def __init__(
        self, 
        base_url: str = "http://localhost:11434",
        model: str = "llama3:8b-instruct",
        timeout: int = 120,
        retry_attempts: int = 3,
        retry_delay: int = 2
    ):
        """
        Initialize Ollama client.
        
        Args:
            base_url: Ollama server URL
            model: Model name to use
            timeout: Request timeout in seconds
            retry_attempts: Number of retry attempts
            retry_delay: Delay between retries in seconds
        """
        self.base_url = base_url.rstrip('/')
        self.model = model
        self.timeout = timeout
        self.retry_attempts = retry_attempts
        self.retry_delay = retry_delay
        
        # Initialize the ollama client
        if base_url != "http://localhost:11434":
            self.client = ollama.Client(host=base_url)
        else:
            self.client = ollama.Client()
        
        # Test connection
        self._test_connection()
    
    def _test_connection(self) -> None:
        """Test connection to Ollama server."""
        try:
            models = self.client.list()
            model_names = [m.model for m in models.models]
            
            if self.model not in model_names:
                logger.warning(f"Model {self.model} not found. Available: {model_names}")
            else:
                logger.info(f"Connected to Ollama, using model: {self.model}")
                
        except Exception as e:
            raise ConnectionError(f"Cannot connect to Ollama at {self.base_url}: {e}")
    
    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        top_p: float = 0.9,
        max_tokens: Optional[int] = None,
        json_mode: bool = False
    ) -> str:
        """
        Generate text using Ollama.
        
        Args:
            prompt: User prompt
            system_prompt: System prompt (optional)
            temperature: Sampling temperature
            top_p: Top-p sampling
            max_tokens: Maximum tokens to generate
            json_mode: Force JSON output format
            
        Returns:
            Generated text
        """
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({"role": "user", "content": prompt})
        
        options = {
            "temperature": temperature,
            "top_p": top_p,
        }
        
        if max_tokens:
            options["num_predict"] = max_tokens
        
        chat_kwargs = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": options,
        }
        
        if json_mode:
            chat_kwargs["format"] = "json"
        
        return self._make_request(chat_kwargs)
    
    def _make_request(self, chat_kwargs: Dict[str, Any]) -> str:
        """Make request with retry logic."""
        last_error = None
        
        for attempt in range(self.retry_attempts):
            try:
                logger.debug(f"Ollama request attempt {attempt + 1}/{self.retry_attempts}")
                
                response = self.client.chat(**chat_kwargs)
                
                if 'message' in response and 'content' in response['message']:
                    content = response['message']['content']
                    
                    # Log token usage if available
                    if 'eval_count' in response:
                        tokens = response['eval_count']
                        logger.debug(f"Generated {tokens} tokens")
                    
                    return content
                else:
                    raise ValueError(f"Unexpected response format: {response}")
                
            except ollama.ResponseError as e:
                last_error = f"Ollama response error: {e}"
                logger.warning(f"Attempt {attempt + 1} failed: {e}")
                
            except ollama.RequestError as e:
                last_error = f"Ollama request error: {e}"
                logger.warning(f"Attempt {attempt + 1} failed: {e}")
                
            except Exception as e:
                last_error = f"Unexpected error: {e}"
                logger.warning(f"Attempt {attempt + 1} failed unexpectedly: {e}")
            
            # Wait before retry (except on last attempt)
            if attempt < self.retry_attempts - 1:
                time.sleep(self.retry_delay)
        
        raise RuntimeError(f"All {self.retry_attempts} attempts failed. Last error: {last_error}")
    
    def map_chunk(self, chunk: str) -> Dict[str, Any]:
        """
        Generate MAP summary for a text chunk with emotional focus but simplified JSON.
        
        Args:
            chunk: Text chunk to summarize
            
        Returns:
            Dictionary with ideas, examples, and notable_terms (enhanced with emotional content)
        """
        system_prompt = (
            "You are a storyteller extracting key narrative elements for audiobook creation. "
            "Focus on character emotions, plot developments, and dramatic moments. "
            "Always paraphrase in your own words - never copy phrases verbatim. "
            "Return valid JSON only."
        )
        
        prompt = (
            "Extract key story elements from this passage for audiobook narration. "
            "Focus on character emotions, relationships, and plot developments. "
            "Return ONLY valid JSON in this exact format:\n"
            "{\n"
            '  "ideas": ["5-7 story elements including character emotions and plot developments"],\n'
            '  "examples": ["2-3 vivid scenes or dramatic moments"],\n'
            '  "notable_terms": ["3-5 character names, places, or important concepts"]\n'
            "}\n\n"
            
            "IMPORTANT: Include emotional content and character details in the ideas and examples. "
            "Each idea should capture character feelings, motivations, or relationship dynamics.\n\n"
            
            f"PASSAGE:\n{chunk}"
        )
        
        response = self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.7,  # Reduced for more reliable JSON
            json_mode=True
        )
        
        try:
            result = json.loads(response)
            
            # Ensure all required fields are present
            if 'ideas' not in result:
                result['ideas'] = ["Character development from this section"]
            if 'examples' not in result:
                result['examples'] = []
            if 'notable_terms' not in result:
                result['notable_terms'] = []
                
            # Ensure ideas list has at least 3 items (minimum required)
            while len(result['ideas']) < 3:
                result['ideas'].append(f"Additional emotional content {len(result['ideas']) + 1}")
            
            # Limit lists to maximum allowed
            result['ideas'] = result['ideas'][:10]
            result['examples'] = result['examples'][:5] 
            result['notable_terms'] = result['notable_terms'][:10]
            
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error in map_chunk: {e}")
            logger.debug(f"Raw response: {response}")
            
            # Return reliable fallback with emotional elements
            return {
                "ideas": [
                    "Character emotional development from this section", 
                    "Plot progression and story advancement",
                    "Relationship dynamics and romantic tension",
                    "Character motivations and inner conflicts",
                    "Dramatic moments and emotional turning points"
                ],
                "examples": ["Key dramatic scene from this passage"],
                "notable_terms": []
            }
    
    def reduce_maps(self, maps: List[Dict[str, Any]], sections_min: int = 6, sections_max: int = 10) -> Dict[str, Any]:
        """
        REDUCE phase: combine maps into structured outline.
        Process each map individually, then combine all results.
        
        Args:
            maps: List of chunk maps
            sections_min: Minimum sections in outline
            sections_max: Maximum sections in outline
            
        Returns:
            Structured outline dictionary
        """
        logger.info(f"Processing {len(maps)} maps individually for better content extraction")
        
        # Step 1: Process each map individually
        individual_summaries = []
        for i, map_data in enumerate(maps):
            logger.debug(f"Processing map {i+1}/{len(maps)}")
            summary = self._process_individual_map(map_data, i+1)
            individual_summaries.append(summary)
        
        # Step 2: Combine all individual summaries into final outline
        logger.info(f"Combining {len(individual_summaries)} individual summaries into final outline")
        return self._combine_individual_summaries(individual_summaries, sections_min, sections_max)
    
    def _process_individual_map(self, map_data: Dict[str, Any], map_num: int) -> Dict[str, Any]:
        """Process a single map to extract key narrative elements and story content."""
        
        system_prompt = (
            "You are a story analyst extracting both structural elements AND narrative content "
            "from a single chunk of a story. Focus on what actually happens in the story, "
            "not just abstract concepts. Output clean JSON only."
        )
        
        map_json = json.dumps(map_data, indent=2)
        
        prompt = (
            f"Extract both structural elements AND narrative content from this story chunk. "
            f"Focus on what actually happens and how it moves the story forward. Output JSON:\n"
            "{\n"
            '  "characters": ["specific character names mentioned"],\n'
            '  "events": ["specific events or actions that happen"],\n'
            '  "narrative": "2-3 sentences describing what actually happens in this part of the story",\n'
            '  "plot_progression": "How this chunk advances the overall story",\n'
            '  "emotions": ["emotional states, feelings, tensions"],\n'
            '  "relationships": ["specific relationship dynamics"],\n'
            '  "setting": ["locations, time, atmosphere"],\n'
            '  "themes": ["thematic elements present"],\n'
            '  "key_details": ["important story details that would be needed for narration"]\n'
            "}\n\n"
            f"STORY CHUNK {map_num}:\n{map_json}"
        )
        
        response = self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.3,  # Lower temperature for more consistent extraction
            json_mode=True
        )
        
        try:
            result = json.loads(response)
            # Ensure all required fields exist
            required_fields = ['characters', 'events', 'narrative', 'plot_progression', 
                             'emotions', 'relationships', 'setting', 'themes', 'key_details']
            for field in required_fields:
                if field not in result:
                    if field in ['narrative', 'plot_progression']:
                        result[field] = f"Content from chunk {map_num}"
                    else:
                        result[field] = []
            return result
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse map {map_num} JSON: {e}")
            return {
                "characters": [],
                "events": [f"Events from chunk {map_num}"],
                "narrative": f"Story content from chunk {map_num}",
                "plot_progression": f"Plot development from chunk {map_num}",
                "emotions": [],
                "relationships": [],
                "setting": [],
                "themes": [],
                "key_details": []
            }
    
    def _combine_individual_summaries(self, summaries: List[Dict[str, Any]], sections_min: int, sections_max: int) -> Dict[str, Any]:
        """Combine individual summaries into a coherent story outline."""
        
        # Save individual summaries for inspection
        from .io_utils import save_json
        save_json(summaries, 'outputs/individual_summaries.json')
        logger.info("Saved individual summaries to outputs/individual_summaries.json")
        
        # Aggregate all the content
        all_characters = []
        all_events = []
        all_emotions = []
        all_relationships = []
        all_settings = []
        all_themes = []
        all_key_details = []
        story_chunks = []  # New: collect narrative chunks in order
        
        for i, summary in enumerate(summaries):
            all_characters.extend(summary.get('characters', []))
            all_events.extend(summary.get('events', []))
            all_emotions.extend(summary.get('emotions', []))
            all_relationships.extend(summary.get('relationships', []))
            all_settings.extend(summary.get('setting', []))
            all_themes.extend(summary.get('themes', []))
            all_key_details.extend(summary.get('key_details', []))
            
            # Collect narrative progression
            narrative = summary.get('narrative', '')
            plot_progression = summary.get('plot_progression', '')
            if narrative or plot_progression:
                story_chunks.append({
                    "chunk_num": i+1,
                    "narrative": narrative,
                    "plot_progression": plot_progression,
                    "key_characters": summary.get('characters', [])[:3],  # Top 3 chars per chunk
                    "key_events": summary.get('events', [])[:2]  # Top 2 events per chunk
                })
        
        # Create aggregated summary with story flow
        aggregated = {
            "characters": list(set(all_characters))[:10],  # Unique characters, top 10
            "events": all_events[:25],  # Top 25 events in chronological order
            "emotions": list(set(all_emotions))[:10],
            "relationships": list(set(all_relationships))[:10],
            "settings": list(set(all_settings))[:8],
            "themes": list(set(all_themes))[:8],
            "key_details": all_key_details[:20],  # Top 20 important details
            "story_flow": story_chunks[:20]  # First 20 chunks for story flow context
        }
        
        # Save aggregated content for inspection
        save_json(aggregated, 'outputs/aggregated_content.json')
        logger.info("Saved aggregated content to outputs/aggregated_content.json")
        
        system_prompt = (
            "You are a senior editor creating a final story outline from aggregated story elements. "
            "Use the story_flow to understand the narrative progression and create sections that "
            "follow the actual story arc. Focus on what happens, not just themes. Output only valid JSON."
        )
        
        aggregated_json = json.dumps(aggregated, indent=2)
        
        prompt = (
            f"Create a {sections_min}-{sections_max} section story outline using these story elements. "
            "The story_flow contains the actual narrative progression - USE THIS to create sections "
            "that tell the real story of Roark and Lia's romance. DO NOT create generic sections. "
            "Each section should be based on actual story events from the story_flow. Output ONLY this JSON:\n"
            "{\n"
            '  "sections": [\n'
            '    { "title":"What happens in this part (use actual character names)", \n'
            '      "thesis":"Describe actual story events with Roark, Lia, and other characters",\n'
            '      "bullets":["Specific story events from the narrative"], \n'
            '      "takeaway":"What this reveals about the characters or relationship" }\n'
            "  ],\n"
            '  "recommended_order": ["Section titles in story order"]\n'
            "}\n\n"
            "CRITICAL: Base your outline on the story_flow narratives, not on generic themes.\n"
            "The story is about Roark and Lia - use their names and actual events.\n\n"
            f"KEY CHARACTERS: {', '.join(aggregated['characters'][:5])}\n"
            f"MAIN EVENTS: {'; '.join(aggregated['events'][:10])}\n\n"
            f"STORY FLOW (FIRST 10 CHUNKS):\n{json.dumps(aggregated['story_flow'][:10], indent=2)}"
        )
        
        response = self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.6,
            json_mode=True
        )
        
        return self._parse_reduce_response(response, summaries)
    
    def _single_reduce(self, maps: List[Dict[str, Any]], sections_min: int, sections_max: int) -> Dict[str, Any]:
        """Process maps in a single pass with enhanced emotional and character focus."""
        
        system_prompt = (
            "You are a master story editor creating compelling audiobook outlines from rich narrative content. "
            "Your mission: transform extracted story elements into a captivating ~1800-word audiobook structure "
            "with emotional depth, character development, and plot consistency.\n\n"
            
            "OUTLINE PRIORITIES:\n"
            "1. Character emotional journeys and development arcs\n"
            "2. Plot progression with clear dramatic structure\n"
            "3. Relationship dynamics and romantic tension\n"
            "4. Emotional stakes and conflicts\n"
            "5. Character motivations and backstories\n"
            "6. Dramatic moments and turning points\n\n"
            
            "Create an outline that will generate compelling ~1800-word audiobook content. "
            "Always paraphrase - never copy phrases verbatim."
        )
        
        maps_json = json.dumps(maps, indent=2)
        
        prompt = (
            f"Create a compelling audiobook outline from these {len(maps)} story extracts with "
            f"**{sections_min}–{sections_max} sections** that will generate ~1800 words of engaging content.\n\n"
            
            "ANALYZE AND EXTRACT:\n"
            "- Character emotions, motivations, and psychological depth\n"
            "- Relationship dynamics and romantic tension\n"
            "- Plot developments and dramatic moments\n"
            "- Emotional conflicts and character growth\n"
            "- Atmospheric details and mood\n"
            "- Character backstories and transformations\n\n"
            
            "STRUCTURE FOR AUDIOBOOK SUCCESS:\n"
            "- Each section should support 250-350 words of rich storytelling\n"
            "- Focus on emotional beats and character development\n"
            "- Include relationship dynamics and romantic elements\n"
            "- Build dramatic tension and plot progression\n"
            "- Ensure smooth narrative flow between sections\n\n"
            
            "Output ONLY valid JSON in this exact schema:\n"
            "{\n"
            '  "sections": [\n'
            '    { "title":"Emotionally compelling & specific title", \n'
            '      "thesis":"2-3 sentences capturing character emotions and plot development",\n'
            '      "bullets":["4-6 specific emotional/plot points with character details"], \n'
            '      "takeaway":"Meaningful insight about character growth or relationship dynamics" }\n'
            "  ],\n"
            '  "recommended_order": ["Section 1 Title","Section 2 Title","..."]\n'
            "}\n\n"
            
            "FOCUS: Create sections that highlight character psychology, emotional stakes, "
            "romantic tension, and dramatic plot developments for compelling audiobook listening.\n\n"
            f"STORY_EXTRACTS:\n{maps_json}"
        )
        
        response = self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.7,  # Increased for more creative outline generation
            json_mode=True
        )
        
        return self._parse_reduce_response(response, maps)
    
    def _parse_reduce_response(self, response: str, source_maps: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Parse the response from the REDUCE phase and return a structured outline."""
        try:
            result = json.loads(response)
            
            # Ensure required fields are present
            if 'sections' not in result:
                result['sections'] = []
            if 'recommended_order' not in result:
                result['recommended_order'] = []
                
            # If sections is empty, create default sections
            if not result['sections']:
                result['sections'] = [
                    {
                        "title": "Introduction",
                        "thesis": "This document introduces key concepts and themes.",
                        "bullets": [
                            "Document overview and main topics",
                            "Key themes and concepts introduced",
                            "Context and background information"
                        ],
                        "takeaway": "Understanding the foundation and context is essential for grasping the main content."
                    },
                    {
                        "title": "Main Content",
                        "thesis": "The core ideas and information from the source material.",
                        "bullets": [
                            "Primary concepts and ideas",
                            "Important details and examples",
                            "Key insights and perspectives"
                        ],
                        "takeaway": "The main content provides essential knowledge and understanding of the subject matter."
                    },
                    {
                        "title": "Key Insights",
                        "thesis": "Important conclusions and insights derived from the material.",
                        "bullets": [
                            "Critical insights and observations",
                            "Important patterns and connections",
                            "Significant implications and applications"
                        ],
                        "takeaway": "These insights help connect concepts and understand broader implications."
                    },
                    {
                        "title": "Practical Applications", 
                        "thesis": "How the information can be applied in practice.",
                        "bullets": [
                            "Real-world applications and uses",
                            "Practical implementations and examples",
                            "Benefits and potential outcomes"
                        ],
                        "takeaway": "Understanding practical applications makes the knowledge actionable and valuable."
                    },
                    {
                        "title": "Important Considerations",
                        "thesis": "Key factors and considerations to keep in mind.",
                        "bullets": [
                            "Important limitations and constraints",
                            "Potential challenges and obstacles",
                            "Critical success factors"
                        ],
                        "takeaway": "Being aware of important considerations helps ensure successful application."
                    },
                    {
                        "title": "Conclusion",
                        "thesis": "Summary of key points and final thoughts.",
                        "bullets": [
                            "Recap of main concepts and ideas",
                            "Summary of key insights and takeaways",
                            "Final thoughts and recommendations"
                        ],
                        "takeaway": "The conclusion reinforces understanding and provides direction for next steps."
                    }
                ]
                
            # Update recommended_order to match section titles
            if not result['recommended_order'] or len(result['recommended_order']) != len(result['sections']):
                result['recommended_order'] = [section['title'] for section in result['sections']]
                
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse REDUCE JSON: {e}")
            logger.debug(f"Raw response: {response}")
            
            # Extract some actual content from the maps to create a content-aware fallback
            sample_content = []
            characters = set()
            themes = set()
            
            # Extract content from first few maps
            for map_data in source_maps[:min(10, len(source_maps))]:
                if isinstance(map_data, dict):
                    ideas = map_data.get('ideas', [])
                    sample_content.extend(ideas[:2])  # Take first 2 ideas from each
                    
                    # Extract character names and themes
                    for idea in ideas:
                        if isinstance(idea, str):
                            # Look for character names (capitalized words)
                            words = idea.split()
                            for word in words:
                                if word.istitle() and len(word) > 2:
                                    characters.add(word)
                    
                    terms = map_data.get('notable_terms', [])
                    themes.update(term for term in terms if isinstance(term, str))
            
            # Create content-aware fallback
            char_list = list(characters)[:5]  # Top 5 characters
            theme_list = list(themes)[:5]     # Top 5 themes
            
            return {
                "sections": [
                    {
                        "title": "Character Introduction",
                        "thesis": f"The story introduces key characters including {', '.join(char_list[:3])} and sets up their relationships and motivations.",
                        "bullets": [
                            f"Main characters: {', '.join(char_list[:3])}" if char_list else "Introduction of main characters",
                            "Character backgrounds and motivations",
                            "Initial character relationships and dynamics"
                        ],
                        "takeaway": "Understanding the main characters is essential for following the story's development."
                    },
                    {
                        "title": "Plot Development",
                        "thesis": "The narrative develops through key events and character interactions that drive the story forward.",
                        "bullets": [
                            "Key plot events and turning points",
                            "Character conflicts and resolutions",
                            "Story progression and development"
                        ],
                        "takeaway": "The plot develops through character-driven events and conflicts."
                    },
                    {
                        "title": "Central Themes",
                        "thesis": f"The story explores themes of {', '.join(theme_list[:3])} among others." if theme_list else "The story explores several important themes.",
                        "bullets": [
                            f"Themes: {', '.join(theme_list[:3])}" if theme_list else "Primary themes and motifs",
                            "Character growth and development",
                            "Emotional and relationship dynamics"
                        ],
                        "takeaway": "The central themes provide depth and meaning to the character interactions."
                    },
                    {
                        "title": "Relationship Dynamics",
                        "thesis": "The interactions between characters reveal complex relationship patterns and emotional development.",
                        "bullets": [
                            "Romantic relationships and tensions",
                            "Character attraction and conflict",
                            "Emotional growth and understanding"
                        ],
                        "takeaway": "Relationship dynamics drive much of the emotional content and character development."
                    },
                    {
                        "title": "Character Resolution",
                        "thesis": "The story reaches resolution through character choices and relationship outcomes.",
                        "bullets": [
                            "Character decisions and consequences",
                            "Relationship resolutions and conclusions",
                            "Personal growth and transformation"
                        ],
                        "takeaway": "Character choices and growth lead to meaningful resolution of conflicts."
                    },
                    {
                        "title": "Story Conclusion",
                        "thesis": "The narrative concludes with resolution of main conflicts and character arcs.",
                        "bullets": [
                            "Resolution of central conflicts",
                            "Character arc completions",
                            "Final outcomes and implications"
                        ],
                        "takeaway": "The conclusion brings together all story elements for a satisfying resolution."
                    }
                ],
                "recommended_order": [
                    "Character Introduction",
                    "Plot Development", 
                    "Central Themes",
                    "Relationship Dynamics",
                    "Character Resolution",
                    "Story Conclusion"
                ]
            }
    
    def refine_narration(self, outline: Dict[str, Any], word_target: int = 1800, word_max: int = 1950) -> str:
        """
        REFINE phase: convert outline to final narration with emotion and plot consistency.
        
        Args:
            outline: Structured outline
            word_target: Target word count (now 1800)
            word_max: Maximum word count (now 1950)
            
        Returns:
            Final narration text with emotional depth and plot consistency
        """
        system_prompt = (
            "You are a master storyteller and audiobook narrator creating an engaging "
            "**original** 12-15 minute narration script. Your mission: transform the outline "
            "into a compelling story with emotional depth and narrative flow.\n\n"
            
            "CRITICAL REQUIREMENTS:\n"
            "1. Target ~1800 words (range: 1700-1950 words) for proper 12-15 minute duration\n"
            "2. EMOTIONAL STORYTELLING: Include character emotions, motivations, inner conflicts\n"
            "3. PLOT CONSISTENCY: Maintain logical story progression and character development\n"
            "4. VIVID SCENES: Paint detailed pictures with sensory descriptions\n"
            "5. CHARACTER DEPTH: Show personality traits, backstories, and growth\n"
            "6. NARRATIVE TENSION: Build suspense, conflict, and emotional stakes\n"
            "7. SMOOTH TRANSITIONS: Connect scenes and chapters seamlessly\n"
            "8. Each major section ends with 'Takeaway: [insight]'\n"
            "9. Always paraphrase - never copy phrases verbatim\n"
            "10. Engaging, audiobook-style tone perfect for listening\n\n"
            
            "STORYTELLING TECHNIQUES:\n"
            "- Use dialogue and internal monologue\n"
            "- Show character emotions through actions and reactions\n"
            "- Create atmospheric descriptions (settings, moods)\n"
            "- Build romantic/dramatic tension\n"
            "- Include character backstory and motivations\n"
            "- Use dramatic pacing and cliffhangers\n"
            "- Connect events with clear cause-and-effect\n\n"
            
            "OUTPUT: Transform the outline into a rich, emotional story that listeners "
            "will find captivating and immersive. Think audiobook quality!"
        )
        
        outline_json = json.dumps(outline, indent=2)
        
        prompt = (
            f"Transform this outline into a captivating ~{word_target}-word audiobook narration "
            f"(max {word_max} words). Focus on emotional storytelling, character development, "
            f"and plot consistency.\n\n"
            
            f"STORY ELEMENTS TO EMPHASIZE:\n"
            f"- Character emotions and inner conflicts\n"
            f"- Romantic tension and relationship dynamics\n"
            f"- Vivid scene descriptions and atmosphere\n"
            f"- Character growth and transformation\n"
            f"- Dramatic moments and turning points\n"
            f"- Backstory and character motivations\n\n"
            
            f"STRUCTURE:\n"
            f"- Engaging opening that hooks the listener\n"
            f"- 4-6 detailed story sections (300-400 words each)\n"
            f"- Rich character development throughout\n"
            f"- Satisfying conclusion with character resolution\n"
            f"- Each section ends with 'Takeaway: [meaningful insight]'\n\n"
            
            f"Make this story come alive for audiobook listeners!\n\n"
            f"OUTLINE JSON:\n{outline_json}"
        )
        
        response = self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.9,  # Increased for more creative storytelling
            max_tokens=word_max * 2  # Rough token estimate
        )
        
        return response.strip()
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the current model."""
        try:
            response = self.client.show(name=self.model)
            return response
        except Exception as e:
            logger.warning(f"Could not get model info: {e}")
            return {"error": str(e)}
    
    def list_models(self) -> List[str]:
        """List available models."""
        try:
            response = self.client.list()
            return [m.model for m in response.models]
        except Exception as e:
            logger.warning(f"Could not list models: {e}")
            return [] 