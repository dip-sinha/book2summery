"""
Tests for SSML generation module.
"""

import pytest
from src.ssml import SSMLGenerator


class TestSSMLGenerator:
    """Test SSML generation functionality."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.generator = SSMLGenerator()
    
    def test_generate_basic_ssml(self):
        """Test basic SSML generation."""
        text = "This is a test paragraph.\n\nThis is another paragraph."
        ssml = self.generator.generate_ssml(text)
        
        assert ssml.startswith('<speak>')
        assert ssml.endswith('</speak>')
        assert '<p>' in ssml
        assert '</p>' in ssml
    
    def test_split_into_sections(self):
        """Test text splitting into sections."""
        text = """Introduction paragraph.

This is the first section.

Takeaway: This is a key point.

This is the second section.

Takeaway: Another key point."""
        
        sections = self.generator._split_into_sections(text)
        
        assert len(sections) >= 2
        assert any('Takeaway' in section for section in sections)
    
    def test_split_by_length(self):
        """Test fallback length-based splitting."""
        # Create text without natural section breaks
        text = "Word " * 1000
        sections = self.generator._split_by_length(text, target_length=100)
        
        assert len(sections) > 1
        assert all(len(section) <= 150 for section in sections)  # Allow some variance
    
    def test_clean_text_for_ssml(self):
        """Test text cleaning for SSML compatibility."""
        text = 'Text with "quotes" & <tags> and special chars: åëî'
        cleaned = self.generator._clean_text_for_ssml(text)
        
        assert '&amp;' in cleaned
        assert '&lt;' in cleaned
        assert '&gt;' in cleaned
        assert '&quot;' in cleaned
        # Special chars should be removed
        assert 'åëî' not in cleaned
    
    def test_add_emphasis(self):
        """Test emphasis tag addition."""
        text = "This is important and crucial for understanding."
        emphasized, count = self.generator._add_emphasis(text, max_emphasis=2)
        
        assert '<emphasis' in emphasized
        assert count > 0
        assert count <= 2
    
    def test_add_emphasis_limit(self):
        """Test emphasis limit enforcement."""
        text = "Important crucial essential key vital critical."
        emphasized, count = self.generator._add_emphasis(text, max_emphasis=2)
        
        # Should not exceed limit
        assert count <= 2
        assert emphasized.count('<emphasis') <= 2
    
    def test_add_prosody(self):
        """Test prosody tag addition."""
        text = "In conclusion, this is the final point. Takeaway: Remember this."
        with_prosody = self.generator._add_prosody(text)
        
        assert '<prosody' in with_prosody
        assert 'rate="90%"' in with_prosody
        assert 'pitch="+1st"' in with_prosody
    
    def test_process_paragraph(self):
        """Test paragraph processing."""
        paragraph = "This is important text with a takeaway."
        ssml_para, emphasis_used = self.generator._process_paragraph(
            paragraph, current_emphasis=0, max_emphasis=5
        )
        
        assert ssml_para.startswith('<p>')
        assert ssml_para.endswith('</p>')
        assert isinstance(emphasis_used, int)
    
    def test_validate_ssml_valid(self):
        """Test SSML validation with valid markup."""
        valid_ssml = '<speak><p>Hello world</p></speak>'
        
        # Should not raise exception
        self.generator._validate_ssml(valid_ssml)
    
    def test_validate_ssml_invalid(self):
        """Test SSML validation with invalid markup."""
        invalid_ssml = '<speak><p>Unclosed paragraph</speak>'
        
        with pytest.raises(ValueError, match="Invalid SSML markup"):
            self.generator._validate_ssml(invalid_ssml)
    
    def test_get_ssml_stats(self):
        """Test SSML statistics gathering."""
        ssml = '''<speak>
        <p>First <emphasis>paragraph</emphasis></p>
        <break time="400ms"/>
        <p>Second paragraph with <prosody rate="90%">slow speech</prosody></p>
        </speak>'''
        
        stats = self.generator.get_ssml_stats(ssml)
        
        assert stats['paragraph_count'] == 2
        assert stats['emphasis_count'] == 1
        assert stats['prosody_count'] == 1
        assert stats['break_count'] == 1
        assert 'estimated_duration_minutes' in stats
    
    def test_get_ssml_stats_error(self):
        """Test SSML stats with invalid markup."""
        invalid_ssml = '<invalid xml>'
        stats = self.generator.get_ssml_stats(invalid_ssml)
        
        assert 'error' in stats
    
    def test_preview_ssml(self):
        """Test SSML preview generation."""
        ssml = '<speak><p>This is a test paragraph for preview.</p></speak>'
        preview = self.generator.preview_ssml(ssml, max_length=20)
        
        assert len(preview) <= 23  # 20 + "..."
        assert 'test' in preview.lower()
    
    def test_save_ssml(self, tmp_path):
        """Test SSML file saving."""
        ssml = '<speak><p>Test content</p></speak>'
        output_file = tmp_path / "test.ssml"
        
        self.generator.save_ssml(ssml, str(output_file))
        
        assert output_file.exists()
        content = output_file.read_text(encoding='utf-8')
        assert 'Test content' in content
    
    def test_section_breaks(self):
        """Test section break insertion."""
        text = "Section 1.\n\nTakeaway: Point 1.\n\nSection 2.\n\nTakeaway: Point 2."
        ssml = self.generator.generate_ssml(text)
        
        # Should have section breaks
        assert f'<break time="{self.generator.section_break}"/>' in ssml
    
    def test_paragraph_breaks(self):
        """Test paragraph break insertion."""
        text = "Paragraph 1.\n\nParagraph 2."
        ssml = self.generator.generate_ssml(text)
        
        # Should have paragraph breaks
        assert f'<break time="{self.generator.paragraph_break}"/>' in ssml 