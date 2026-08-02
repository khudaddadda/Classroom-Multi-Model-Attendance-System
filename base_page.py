# base_page.py - Base class for all pages with language support

import customtkinter as ctk
from languages import tr, trd, lang
from translation_helper import WidgetRegistry
from rtl_widgets import RTLTextHandler, CTkLabelRTL, CTkButtonRTL, CTkEntryRTL, fix_all_children_rtl


class BasePage(ctk.CTkFrame):
    """Base class for all pages with automatic translation support"""
    
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.translatable_widgets = []
        self.register_translatable_widgets()
    
    def register_translatable_widgets(self):
        """Override this method to register widgets for translation"""
        pass
    
    def add_translatable_widget(self, widget, text_key=None, is_button=False):
        """Add a widget to be automatically translated"""
        self.translatable_widgets.append({
            'widget': widget,
            'text_key': text_key,
            'is_button': is_button
        })
    
    def refresh_language(self):
        """
        Refresh all translatable widgets for the current language.
        Called by Dashboard (which rebuilds in-place rather than recreating).
        For Login/Register, main.py rebuilds the whole page instead.
        """
        from translation_helper import WidgetRegistry
        # Global registry: updates text + RTL alignment for all registered widgets
        WidgetRegistry.refresh_all()
        is_rtl = RTLTextHandler.is_rtl()
        
        for item in self.translatable_widgets:
            widget = item['widget']
            text_key = item['text_key']
            
            if widget.winfo_exists():
                try:
                    # Use trd() for plain ctk widgets (word-reversal for Tkinter LTR engine)
                    # CTkLabelRTL/CTkButtonRTL handle reversal in their configure() override
                    if hasattr(widget, '_natural_text'):
                        new_text = tr(text_key)  # RTL-aware widget: auto-reverses
                    else:
                        new_text = trd(text_key)  # plain widget: pre-reverse words
                    
                    # Update text
                    widget.configure(text=new_text)
                    
                    # Update alignment based on new language
                    if hasattr(widget, 'update_alignment'):
                        # For RTL-aware widgets (CTkLabelRTL, CTkButtonRTL, etc.)
                        widget.update_alignment()
                    else:
                        # For standard widgets, apply basic alignment
                        if is_rtl:
                            if item['is_button']:
                                try:
                                    widget.configure(anchor="center")
                                except:
                                    pass
                            else:
                                try:
                                    widget.configure(anchor="e", justify="right")
                                except:
                                    pass
                        else:
                            if not item['is_button']:
                                try:
                                    widget.configure(anchor="w", justify="left")
                                except:
                                    pass
                            
                except Exception as e:
                    print(f"Translation error for {text_key}: {e}")
        
        # Also apply RTL alignment recursively to any remaining plain widgets
        fix_all_children_rtl(self)

        # Also refresh any child frames that have refresh_language method
        for child in self.winfo_children():
            if hasattr(child, 'refresh_language'):
                child.refresh_language()
            elif hasattr(child, 'update_alignment'):
                child.update_alignment()
        
        # Force update the UI
        self.update_idletasks()
    
    def create_translating_label(self, parent, text_key, **kwargs):
        """Create a translating label with RTL support"""
        # Set default anchor based on current language
        if RTLTextHandler.is_rtl():
            if 'anchor' not in kwargs:
                kwargs['anchor'] = "e"
            if 'justify' not in kwargs:
                kwargs['justify'] = "right"
        else:
            if 'anchor' not in kwargs:
                kwargs['anchor'] = "w"
            if 'justify' not in kwargs:
                kwargs['justify'] = "left"
        
        label = CTkLabelRTL(parent, text=tr(text_key), **kwargs)
        self.add_translatable_widget(label, text_key)
        return label
    
    def create_translating_button(self, parent, text_key, command, **kwargs):
        """Create a translating button with RTL support"""
        # Buttons always centered, regardless of language
        if 'anchor' not in kwargs:
            kwargs['anchor'] = "center"
        
        button = CTkButtonRTL(parent, text=tr(text_key), command=command, **kwargs)
        self.add_translatable_widget(button, text_key, is_button=True)
        return button
    
    def create_translating_entry(self, parent, placeholder_key=None, **kwargs):
        """Create a translating entry with RTL support"""
        entry = CTkEntryRTL(parent, **kwargs)
        
        if placeholder_key:
            entry._placeholder_key = placeholder_key
            entry.configure(placeholder_text=tr(placeholder_key))
            self.add_translatable_widget(entry, placeholder_key)
        
        return entry