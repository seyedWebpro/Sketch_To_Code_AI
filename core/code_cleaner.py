import re
from typing import Dict, Any

PERSIAN_ARABIC_REGEX = re.compile(r'[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]')

def has_persian_text(text: str) -> bool:
    """Detects whether text contains Persian or Arabic characters."""
    return bool(PERSIAN_ARABIC_REGEX.search(text))

def extract_html_code(raw_text: str) -> str:
    """Extracts raw HTML from LLM markdown code blocks or raw string."""
    text = raw_text.strip()
    
    # Check for ```html ... ``` pattern
    match = re.search(r'```(?:html)?\s*(<!DOCTYPE[\s\S]*?</html>|<html[\s\S]*?</html>|<div[\s\S]*?</div>|[\s\S]*?)```', text, re.IGNORECASE)
    if match:
        code = match.group(1).strip()
    else:
        # If no triple backticks, check if it starts with <!DOCTYPE or <html
        html_start = text.find("<html")
        if html_start == -1:
            html_start = text.find("<!DOCTYPE")
            
        if html_start != -1:
            html_end = text.rfind("</html>")
            if html_end != -1:
                code = text[html_start:html_end + 7].strip()
            else:
                code = text[html_start:].strip()
        else:
            code = text
            
    return code

def clean_and_enrich_code(raw_llm_code: str, title: str = "Live Generated App") -> str:
    """
    Cleans, enriches, and structures the generated HTML code:
    1. Extracts pure code from markdown blocks.
    2. Detects Persian text and applies RTL + Vazirmatn font.
    3. Guarantees Tailwind CSS and Lucide Icons CDN.
    4. Ensures clean HTML5 wrapper and responsive viewport meta.
    5. Injects interactive toast and state helpers.
    """
    code = extract_html_code(raw_llm_code)
    is_rtl = has_persian_text(code)
    
    # Check if code already contains full HTML structure
    has_html_tag = "<html" in code.lower()
    has_head_tag = "<head" in code.lower()
    has_body_tag = "<body" in code.lower()
    
    # Font & Localization snippet
    if is_rtl:
        html_attrs = 'dir="rtl" lang="fa"'
        font_head = """
    <!-- Persian Vazirmatn Font -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet">
    <style>
      body, button, input, textarea, select {
        font-family: 'Vazirmatn', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
      }
    </style>
        """
    else:
        html_attrs = 'dir="ltr" lang="en"'
        font_head = """
    <!-- Inter Font -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
    <style>
      body, button, input, textarea, select {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
      }
    </style>
        """
        
    tailwind_cdn = '<script src="https://cdn.tailwindcss.com"></script>'
    lucide_cdn = '<script src="https://unpkg.com/lucide@latest"></script>'
    
    # Toast helper script to make any button interactively satisfy the user
    toast_runtime = """
    <!-- Interactive Toast Runtime -->
    <div id="__app_toast_container" style="position: fixed; bottom: 20px; left: 50%; transform: translateX(-50%); z-index: 99999; display: flex; flex-direction: column; gap: 8px; pointer-events: none;"></div>
    <script>
      window.showToast = function(message, type = 'info') {
        const container = document.getElementById('__app_toast_container');
        if (!container) return;
        const toast = document.createElement('div');
        toast.style.pointerEvents = 'auto';
        toast.style.minWidth = '240px';
        toast.style.padding = '10px 18px';
        toast.style.borderRadius = '10px';
        toast.style.fontSize = '14px';
        toast.style.fontWeight = '500';
        toast.style.boxShadow = '0 10px 25px -5px rgba(0, 0, 0, 0.2)';
        toast.style.display = 'flex';
        toast.style.alignItems = 'center';
        toast.style.gap = '10px';
        toast.style.transition = 'all 0.3s ease';
        toast.style.opacity = '0';
        toast.style.transform = 'translateY(10px)';
        
        if (type === 'success') {
          toast.style.backgroundColor = '#10B981';
          toast.style.color = '#ffffff';
        } else if (type === 'error') {
          toast.style.backgroundColor = '#EF4444';
          toast.style.color = '#ffffff';
        } else {
          toast.style.backgroundColor = '#1F2937';
          toast.style.color = '#F9FAFB';
          toast.style.border = '1px solid #374151';
        }
        
        toast.innerHTML = '<span>' + message + '</span>';
        container.appendChild(toast);
        
        requestAnimationFrame(() => {
          toast.style.opacity = '1';
          toast.style.transform = 'translateY(0)';
        });
        
        setTimeout(() => {
          toast.style.opacity = '0';
          toast.style.transform = 'translateY(-10px)';
          setTimeout(() => toast.remove(), 300);
        }, 3200);
      };
      
      // Auto-initialize Lucide Icons if used
      document.addEventListener('DOMContentLoaded', function() {
        if (window.lucide && typeof window.lucide.createIcons === 'function') {
          window.lucide.createIcons();
        }
        
        // Intercept all submit buttons on forms to provide instant feedback without page reload
        document.querySelectorAll('form').forEach(form => {
          form.addEventListener('submit', (e) => {
            e.preventDefault();
            window.showToast(form.getAttribute('data-success') || (document.documentElement.dir === 'rtl' ? 'اطلاعات با موفقیت ثبت شد!' : 'Action completed successfully!'), 'success');
          });
        });
      });
      
      if (window.lucide && typeof window.lucide.createIcons === 'function') {
        window.lucide.createIcons();
      }
    </script>
    """
    
    if not has_html_tag:
        # Wrap standalone fragment into complete page
        full_html = f"""<!DOCTYPE html>
<html {html_attrs}>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    {tailwind_cdn}
    {lucide_cdn}
    {font_head}
</head>
<body class="bg-slate-50 text-slate-800 antialiased min-h-screen">
    {code}
    {toast_runtime}
</body>
</html>"""
        return full_html

    # If already has HTML tag, enrich it
    # 1. Ensure dir and lang
    if is_rtl and 'dir="rtl"' not in code:
        code = re.sub(r'<html([^>]*)>', r'<html\1 dir="rtl" lang="fa">', code, count=1, flags=re.IGNORECASE)
    elif not is_rtl and 'dir=' not in code:
        code = re.sub(r'<html([^>]*)>', r'<html\1 dir="ltr" lang="en">', code, count=1, flags=re.IGNORECASE)
        
    # 2. Inject Tailwind CDN if missing
    if "cdn.tailwindcss.com" not in code:
        if "<head>" in code:
            code = code.replace("<head>", f"<head>\n    {tailwind_cdn}\n    {lucide_cdn}\n    {font_head}")
        else:
            code = f"{tailwind_cdn}\n{lucide_cdn}\n{font_head}\n{code}"
    else:
        # Just ensure font and lucide
        if "<head>" in code:
            code = code.replace("<head>", f"<head>\n    {lucide_cdn}\n    {font_head}")
            
    # 3. Inject toast runtime before </body>
    if "</body>" in code:
        code = code.replace("</body>", f"{toast_runtime}\n</body>")
    else:
        code = f"{code}\n{toast_runtime}"
        
    return code
