import re
from typing import Dict, Any

PERSIAN_ARABIC_REGEX = re.compile(r'[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]')

UNSPLASH_REPLACEMENTS = [
    ("avatar", "https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=300&q=80"),
    ("user", "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&w=300&q=80"),
    ("product", "https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=800&q=80"),
    ("hero", "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=1200&q=80"),
    ("dashboard", "https://images.unsplash.com/photo-1460925895917-afdab827c52f?auto=format&fit=crop&w=800&q=80"),
    ("default", "https://images.unsplash.com/photo-1497366216548-37526070297c?auto=format&fit=crop&w=800&q=80")
]

def has_persian_text(text: str) -> bool:
    """Detects whether text contains Persian or Arabic characters."""
    return bool(PERSIAN_ARABIC_REGEX.search(text))

def sanitize_jsx_attributes(code: str) -> str:
    """
    Converts common React JSX attributes produced by LLMs into valid HTML5 attributes:
    - className="..." -> class="..."
    - htmlFor="..." -> for="..."
    """
    code = re.sub(r'\bclassName\s*=\s*', 'class=', code)
    code = re.sub(r'\bhtmlFor\s*=\s*', 'for=', code)
    return code

def fix_broken_image_sources(code: str) -> str:
    """Replaces empty, dummy, or broken img src attributes with high quality Unsplash photos."""
    def replacer(match):
        full_tag = match.group(0)
        src = match.group(1).strip()
        if not src or src in ["#", "placeholder.png", "image.png", "avatar.png", "logo.png"] or "via.placeholder.com" in src:
            tag_lower = full_tag.lower()
            chosen_url = UNSPLASH_REPLACEMENTS[-1][1]
            for keyword, url in UNSPLASH_REPLACEMENTS:
                if keyword in tag_lower:
                    chosen_url = url
                    break
            return full_tag.replace(f'src="{src}"', f'src="{chosen_url}"').replace(f"src='{src}'", f"src='{chosen_url}'")
        return full_tag

    code = re.sub(r'<img[^>]+src=["\']([^"\']*)["\'][^>]*>', replacer, code, flags=re.IGNORECASE)
    return code

def extract_html_code(raw_text: str) -> str:
    """Extracts raw HTML from LLM markdown code blocks or raw string."""
    text = raw_text.strip()
    
    match = re.search(r'```(?:html|jsx|xml)?\s*(<!DOCTYPE[\s\S]*?</html>|<html[\s\S]*?</html>|<div[\s\S]*?</div>|<main[\s\S]*?</main>|[\s\S]*?)```', text, re.IGNORECASE)
    if match:
        code = match.group(1).strip()
    else:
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

def _css_style_to_jsx(style_str: str) -> str:
    """Converts inline CSS style string (e.g. 'color: red; font-size: 14px') to JSX style object."""
    pairs = []
    for decl in style_str.split(';'):
        if ':' not in decl:
            continue
        prop, val = decl.split(':', 1)
        prop = prop.strip()
        val = val.strip().replace("'", "\\'")
        if not prop or not val:
            continue
        parts = prop.split('-')
        camel_prop = parts[0].lower() + ''.join(p.capitalize() for p in parts[1:])
        pairs.append(f"{camel_prop}: '{val}'")
    return "{ " + ", ".join(pairs) + " }"


def convert_to_react_component(html_code: str, component_name: str = "LiveSketchApp") -> str:
    """
    Converts pure HTML code into a clean, ready-to-copy React (JSX) functional component.
    Auto-closes void tags, converts HTML attributes/styles/comments to JSX, and preserves
    non-runtime script logic inside a useEffect hook.
    """
    safe_name = re.sub(r'[^A-Za-z0-9_$]', '', component_name or '')
    if not safe_name:
        safe_name = "LiveSketchApp"
    elif safe_name[0].isdigit():
        safe_name = f"App{safe_name}"

    body_match = re.search(r'<body[^>]*>([\s\S]*?)</body>', html_code, re.IGNORECASE)
    body_content = body_match.group(1).strip() if body_match else html_code

    # Strip injected runtime toast container and runtime script block
    body_content = re.sub(
        r'<!--\s*Interactive Runtime[\s\S]*?<div id="__app_toast_container"[\s\S]*?</script>',
        '',
        body_content,
        flags=re.IGNORECASE,
    ).strip()

    # Extract user-authored <script> blocks (non-CDN) to preserve inside useEffect
    user_scripts = []
    def _collect_script(match):
        tag_attrs = match.group(1) or ''
        script_body = (match.group(2) or '').strip()
        if 'src=' not in tag_attrs.lower() and script_body:
            user_scripts.append(script_body)
        return ''

    body_content = re.sub(
        r'<script([^>]*)>([\s\S]*?)</script>',
        _collect_script,
        body_content,
        flags=re.IGNORECASE,
    ).strip()

    # Convert HTML comments to JSX comments
    body_content = re.sub(r'<!--([\s\S]*?)-->', lambda m: '{/*' + m.group(1) + '*/}', body_content)

    # Auto-close void tags for valid JSX syntax
    void_tags = ['input', 'img', 'br', 'hr', 'meta', 'link']
    for tag in void_tags:
        pattern = rf'<({tag}\b[^>]*?)(?<!/)>'
        body_content = re.sub(pattern, r'<\1 />', body_content, flags=re.IGNORECASE)

    # Convert inline style="..." or style='...' to JSX style={{ ... }}
    body_content = re.sub(
        r"""\bstyle\s*=\s*(?:"([^"]*)"|'([^']*)')""",
        lambda m: f"style={{{_css_style_to_jsx(m.group(1) if m.group(1) is not None else m.group(2))}}}",
        body_content,
        flags=re.IGNORECASE,
    )

    # Convert inline onclick / onsubmit strings to valid JSX arrow functions
    body_content = re.sub(
        r"""\bonclick\s*=\s*"([^"]*)" """,
        lambda m: f"onClick={{() => {{ {m.group(1).strip()} }}}} ",
        body_content,
        flags=re.IGNORECASE,
    )
    body_content = re.sub(
        r"""\bonclick\s*=\s*"([^"]*)"(?=[>\s/])""",
        lambda m: f"onClick={{() => {{ {m.group(1).strip()} }}}}",
        body_content,
        flags=re.IGNORECASE,
    )
    body_content = re.sub(
        r"""\bonsubmit\s*=\s*"([^"]*)"(?=[>\s/])""",
        lambda m: f"onSubmit={{(e) => {{ e.preventDefault(); {m.group(1).strip()} }}}}",
        body_content,
        flags=re.IGNORECASE,
    )

    # Convert HTML & SVG attributes to JSX equivalents
    attr_map = [
        (r'\bclass\s*=\s*', 'className='),
        (r'\bfor\s*=\s*', 'htmlFor='),
        (r'\btabindex\s*=\s*', 'tabIndex='),
        (r'\breadonly\b', 'readOnly'),
        (r'\bmaxlength\s*=\s*', 'maxLength='),
        (r'\bcolspan\s*=\s*', 'colSpan='),
        (r'\browspan\s*=\s*', 'rowSpan='),
        (r'\bstroke-width\s*=\s*', 'strokeWidth='),
        (r'\bstroke-linecap\s*=\s*', 'strokeLinecap='),
        (r'\bstroke-linejoin\s*=\s*', 'strokeLinejoin='),
        (r'\bviewbox\s*=\s*', 'viewBox='),
    ]
    jsx_content = body_content
    for pat, repl in attr_map:
        jsx_content = re.sub(pat, repl, jsx_content, flags=re.IGNORECASE)

    indented = "\n".join("    " + line for line in jsx_content.splitlines())

    if user_scripts:
        joined_scripts = "\n".join(user_scripts)
        indented_script = "\n".join("    " + line for line in joined_scripts.splitlines())
        imports = "import React, { useState, useEffect } from 'react';"
        effect_block = f"\n  useEffect(() => {{\n{indented_script}\n  }}, []);\n"
    else:
        imports = "import React, { useState } from 'react';"
        effect_block = ""

    react_code = f"""{imports}

export default function {safe_name}() {{{effect_block}
  return (
{indented}
  );
}}
"""
    return react_code

def clean_and_enrich_code(raw_llm_code: str, title: str = "Live Generated App") -> str:
    """
    Cleans, enriches, and structures the generated HTML code:
    1. Extracts pure code from markdown blocks.
    2. Sanitizes JSX attributes into standard HTML.
    3. Replaces broken image placeholders with real photos.
    4. Detects Persian text and applies RTL + Vazirmatn font.
    5. Injects Tailwind CSS, Lucide Icons, and offline fallback styles.
    6. Injects interactive toast, form interceptors, and link guards.
    """
    code = extract_html_code(raw_llm_code)
    code = sanitize_jsx_attributes(code)
    code = fix_broken_image_sources(code)
    
    is_rtl = has_persian_text(code)
    
    has_html_tag = "<html" in code.lower()
    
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
    
    # Fallback CSS in case CDN is slow or offline
    fallback_css = """
    <style>
      /* Fallback basics */
      * { box-sizing: border-box; }
      body { margin: 0; padding: 0; min-height: 100vh; background: #f8fafc; color: #0f172a; line-height: 1.5; }
      a { text-decoration: none; color: inherit; }
      button { cursor: pointer; border: none; outline: none; }
      input, textarea, select { outline: none; font: inherit; }
      img { max-width: 100%; height: auto; display: block; }
      .hidden { display: none; }
      .flex { display: flex; }
      .inline-flex { display: inline-flex; }
      .flex-col { flex-direction: column; }
      .items-center { align-items: center; }
      .justify-between { justify-content: space-between; }
      .justify-center { justify-content: center; }
      .grid { display: grid; gap: 1.5rem; }
      .mx-auto { margin-left: auto; margin-right: auto; }
      .w-full { width: 100%; }
      .max-w-5xl { max-width: 64rem; }
      .p-4 { padding: 1rem; }
      .p-6 { padding: 1.5rem; }
      .p-8 { padding: 2rem; }
      .px-4 { padding-left: 1rem; padding-right: 1rem; }
      .py-2 { padding-top: 0.5rem; padding-bottom: 0.5rem; }
      .py-8 { padding-top: 2rem; padding-bottom: 2rem; }
      .rounded-xl { border-radius: 0.75rem; }
      .rounded-2xl { border-radius: 1rem; }
      .bg-white { background-color: #ffffff; }
      .bg-slate-900 { background-color: #0f172a; color: #f8fafc; }
      .bg-indigo-600 { background-color: #4f46e5; color: #ffffff; }
      .text-white { color: #ffffff; }
      .font-bold { font-weight: 700; }
      .shadow-sm { box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05); }
    </style>
    """
    
    # Interactive Toast, Isolated LocalStorage Persistence, and Sandbox Guards
    toast_runtime = """
    <!-- Interactive Runtime, Isolated LocalStorage Persistence, and Sandbox Guards -->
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
        
        const msgSpan = document.createElement('span');
        msgSpan.textContent = String(message ?? '');
        toast.appendChild(msgSpan);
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
      
      // Isolated LocalStorage Persistence Engine with Sandbox Safety
      (function() {
        const STORAGE_PREFIX = '__app_proto_state_';
        let memFallback = {};
        
        const safeStore = {
          get: function(key) {
            try { return localStorage.getItem(key); } catch(e) { return memFallback[key] || null; }
          },
          set: function(key, val) {
            try { localStorage.setItem(key, val); } catch(e) { memFallback[key] = val; }
          },
          remove: function(key) {
            try { localStorage.removeItem(key); } catch(e) { delete memFallback[key]; }
          }
        };
        
        function saveFormInputs() {
          try {
            document.querySelectorAll('input, textarea, select').forEach((el, index) => {
              const key = el.name || el.id || ('input_' + index);
              if (el.type === 'radio') {
                if (el.checked) {
                  safeStore.set(STORAGE_PREFIX + (el.name || key), el.value);
                }
              } else if (el.type === 'checkbox') {
                safeStore.set(STORAGE_PREFIX + key, el.checked ? '1' : '0');
              } else {
                safeStore.set(STORAGE_PREFIX + key, el.value);
              }
            });
          } catch (e) {
            console.warn('Persistence save error:', e);
          }
        }

        function restoreFormInputs() {
          try {
            document.querySelectorAll('input, textarea, select').forEach((el, index) => {
              const key = el.name || el.id || ('input_' + index);
              if (el.type === 'radio') {
                const savedVal = safeStore.get(STORAGE_PREFIX + (el.name || key));
                if (savedVal !== null) {
                  el.checked = (el.value === savedVal);
                }
              } else {
                const saved = safeStore.get(STORAGE_PREFIX + key);
                if (saved !== null) {
                  if (el.type === 'checkbox') {
                    el.checked = saved === '1';
                  } else {
                    el.value = saved;
                  }
                }
              }
            });
          } catch (e) {
            console.warn('Persistence restore error:', e);
          }
        }

        document.addEventListener('input', saveFormInputs);
        document.addEventListener('change', saveFormInputs);

        document.addEventListener('DOMContentLoaded', function() {
          restoreFormInputs();
          
          if (window.lucide && typeof window.lucide.createIcons === 'function') {
            window.lucide.createIcons();
          }
          
          // Intercept form submissions & resets
          document.querySelectorAll('form').forEach(form => {
            form.addEventListener('submit', (e) => {
              e.preventDefault();
              saveFormInputs();
              window.showToast(form.getAttribute('data-success') || (document.documentElement.dir === 'rtl' ? 'اطلاعات در حافظه مرورگر ذخیره گردید!' : 'Data successfully saved to local storage!'), 'success');
            });
            form.addEventListener('reset', () => {
              form.querySelectorAll('input, textarea, select').forEach((el, index) => {
                const key = el.name || el.id || ('input_' + index);
                safeStore.remove(STORAGE_PREFIX + (el.name || key));
              });
            });
          });

          // Intercept anchor clicks to keep user in preview
          document.querySelectorAll('a').forEach(anchor => {
            anchor.addEventListener('click', (e) => {
              const href = anchor.getAttribute('href');
              if (href && !href.startsWith('#')) {
                e.preventDefault();
                window.showToast((document.documentElement.dir === 'rtl' ? 'لینک تستی: ' : 'Test Link: ') + href, 'info');
              }
            });
          });

          // Small persistence badge in bottom corner
          try {
            const badge = document.createElement('div');
            badge.id = '__persistence_badge';
            badge.style.position = 'fixed';
            badge.style.bottom = '10px';
            badge.style.left = document.documentElement.dir === 'rtl' ? '12px' : 'auto';
            badge.style.right = document.documentElement.dir === 'rtl' ? 'auto' : '12px';
            badge.style.zIndex = '99990';
            badge.style.backgroundColor = 'rgba(15, 23, 42, 0.85)';
            badge.style.backdropFilter = 'blur(6px)';
            badge.style.color = '#94a3b8';
            badge.style.fontSize = '11px';
            badge.style.padding = '4px 10px';
            badge.style.borderRadius = '8px';
            badge.style.border = '1px solid rgba(51, 65, 85, 0.6)';
            badge.style.display = 'flex';
            badge.style.alignItems = 'center';
            badge.style.gap = '6px';
            badge.innerHTML = '<span>💾 ذخیره خودکار داده‌ها فعال است</span><button id="__btn_reset_storage" style="color: #f87171; background: none; border: none; cursor: pointer; text-decoration: underline; font-size: 10px; margin-right: 4px;">پاکسازی</button>';
            document.body.appendChild(badge);

            document.getElementById('__btn_reset_storage').addEventListener('click', function(e) {
              e.preventDefault();
              try {
                Object.keys(localStorage).forEach(k => {
                  if (k.startsWith(STORAGE_PREFIX)) safeStore.remove(k);
                });
              } catch(err) {}
              document.querySelectorAll('input, textarea').forEach(el => el.value = '');
              window.showToast('داده‌های فرم با موفقیت پاکسازی شدند.', 'info');
            });
          } catch(e) {}
        });
      })();
      
      if (window.lucide && typeof window.lucide.createIcons === 'function') {
        window.lucide.createIcons();
      }
    </script>
    """
    
    if not has_html_tag:
        full_html = f"""<!DOCTYPE html>
<html {html_attrs}>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    {fallback_css}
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

    if is_rtl and 'dir="rtl"' not in code:
        code = re.sub(r'<html([^>]*)>', r'<html\1 dir="rtl" lang="fa">', code, count=1, flags=re.IGNORECASE)
    elif not is_rtl and 'dir=' not in code:
        code = re.sub(r'<html([^>]*)>', r'<html\1 dir="ltr" lang="en">', code, count=1, flags=re.IGNORECASE)
        
    head_injections = []
    if "/* Fallback basics */" not in code:
        head_injections.append(fallback_css)
    if "cdn.tailwindcss.com" not in code:
        head_injections.append(tailwind_cdn)
    if "unpkg.com/lucide" not in code:
        head_injections.append(lucide_cdn)
    if "fonts.googleapis.com/css2?family=Vazirmatn" not in code and "fonts.googleapis.com/css2?family=Inter" not in code:
        head_injections.append(font_head)

    if head_injections:
        injection_block = "\n    ".join(head_injections)
        if "<head>" in code:
            code = code.replace("<head>", f"<head>\n    {injection_block}", 1)
        else:
            code = f"{injection_block}\n{code}"

    if "__app_toast_container" not in code:
        if "</body>" in code:
            code = code.replace("</body>", f"{toast_runtime}\n</body>", 1)
        else:
            code = f"{code}\n{toast_runtime}"
        
    return code
