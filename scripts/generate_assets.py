"""Generate matching profile panels and colorful, locally hosted tool badges."""
from copy import deepcopy
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from svg import SVG

ROOT = Path(__file__).resolve().parents[1]
ET.register_namespace('', 'http://www.w3.org/2000/svg')
ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')

BRANDS = {
    'python': '#3776AB', 'typescript': '#3178C6', 'javascript': '#F7DF1E',
    'html5': '#E34F26', 'css3': '#1572B6', 'bash': '#4EAA25',
    'react': '#61DAFB', 'nextjs': '#252525', 'astro': '#BC52EE',
    'vite': '#646CFF', 'tailwindcss': '#06B6D4', 'nodejs': '#5FA04E',
    'nestjs': '#E0234E', 'express': '#454545', 'fastapi': '#009688',
    'postgresql': '#4169A1', 'mongodb': '#47A248', 'redis': '#DC382D',
    'supabase': '#3FCF8E', 'prisma': '#5A67D8', 'numpy': '#4DABCF',
    'pandas': '#7048B6', 'scikitlearn': '#F7931E', 'pytorch': '#EE4C2C',
    'tensorflow': '#FF6F00', 'keras': '#D00000', 'jupyter': '#F37626',
    'docker': '#2496ED', 'aws': '#FF9900', 'nginx': '#009639',
    'linux': '#FCC624', 'git': '#F05032', 'githubactions': '#2088FF',
    'playwright': '#2EAD33', 'jest': '#C21325', 'vitest': '#6E9F18',
    'postman': '#FF6C37', 'npm': '#CB3837', 'pnpm': '#F69220',
}


def hero(theme, mobile=False):
    w, h = (420, 96) if mobile else (840, 76)
    s = SVG(w, h, theme, 'Shane Joseph', 'another tale for the next dreamer...')
    s.rect(0, 0, w, h, 'bg', 0)
    s.text(0, 45, 'Shane Joseph', 36 if mobile else 40, weight=600)
    s.parts.append('<g font-style="italic">')
    if mobile:
        s.text(0, 77, '“another tale for the next dreamer...”', 18, 'fg', 500)
    else:
        s.text(840, 43, '“another tale for the next dreamer...”', 19, 'fg', 500, 'end')
    s.parts.append('</g>')
    return s


def namespace_ids(root, prefix):
    ids = {n.get('id'): prefix+n.get('id') for n in root.iter() if n.get('id')}
    for node in root.iter():
        for key, value in list(node.attrib.items()):
            if key == 'id':
                value = ids[value]
            elif key in {'aria-labelledby', 'aria-describedby'}:
                value = ' '.join(ids.get(v, v) for v in value.split())
            else:
                value = re.sub(r'url\(#([^)]+)\)', lambda m: 'url(#'+ids.get(m[1], m[1])+')', value)
                if value.startswith('#') and value[1:] in ids:
                    value = '#'+ids[value[1:]]
            node.set(key, value)
    return root


def label_color(color):
    values = [int(color[i:i+2], 16)/255 for i in (1, 3, 5)]
    linear = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in values]
    luminance = sum(v*w for v, w in zip(linear, [.2126, .7152, .0722]))
    return '#FFFFFF' if luminance < .179 else '#101820'


def badge(tool):
    label = tool['name']
    width = 50 + len(label)*7
    s = SVG(width, 34, 'dark', label, f'{label} · technology stack')
    color = BRANDS[tool['slug']]
    s.rect(0, 0, width, 30, color, 5)
    s.rect(4, 3, 26, 24, '#10161D', 4)
    logo = deepcopy(ET.parse(ROOT/'assets/stack/logos'/f'{tool["slug"]}.svg').getroot())
    logo.set('x', '8'); logo.set('y', '6')
    logo.set('width', '18'); logo.set('height', '18')
    if tool['slug'] in {'aws', 'express', 'prisma', 'pandas', 'astro', 'bash'}:
        logo.set('fill', s.p['fg'])
        for node in logo.iter():
            for key in ('fill', 'stop-color'):
                if node.get(key, '').lower() in {'#252f3e', '#000', '#000000', '#130754', '#2d3748', '#293138', '#000014', '#150426'}:
                    node.set(key, s.p['fg'])
    s.parts.append(ET.tostring(namespace_ids(logo, tool['slug']+'-logo-'), encoding='unicode'))
    s.text(36, 19.5, label.upper(), 10.5, label_color(color), 600, spacing='.5')
    return s


def panel_header(theme, mobile=False):
    w = 420 if mobile else 840
    s = SVG(w, 60, theme, '02 / Selected projects')
    s.path(f'M15 1 H{w-15} Q{w-1} 1 {w-1} 15 V60 H1 V15 Q1 1 15 1 Z', 'none', 'bg', 0)
    s.path(f'M1 60 V15 Q1 1 15 1 H{w-15} Q{w-1} 1 {w-1} 15 V60', 'border')
    s.text(24, 32, '02 / SELECTED PROJECTS', 11, 'green', 600, spacing='1.4')
    return s


def project_row(project, index, theme, mobile=False, last=False):
    w, body_h = (420, 166) if mobile else (840, 122)
    h = body_h+18 if last else body_h
    s = SVG(w, h, theme, project['name'], project['description']+' Stack: '+project['stack'])
    s.rect(0, 0, w, h, 'bg', 0)
    if last:
        s.path(f'M1 0 V{h-15} Q1 {h-1} 15 {h-1} H{w-15} Q{w-1} {h-1} {w-1} {h-15} V0', 'border')
    else:
        s.line(1, 0, 1, h); s.line(w-1, 0, w-1, h)
    if index:
        s.line(24, 0, w-24, 0)
    s.text(24, 33, project['name'], 24, 'blue', 600)
    s.text(w-24, 32, '↗', 19, 'blue', anchor='end')
    s.lines(24, 62, project['description'], 47 if mobile else 108, 14, 'fg', 22)
    s.text(24, body_h-20, project['stack'], 12, 'muted')
    return s


def tools_panel(config, theme, mobile=False):
    w = 420 if mobile else 840
    x, y = 24, 62
    placed = []
    names = []
    for group in config['tools']:
        for tool in group['items']:
            artwork = badge(tool)
            if x+artwork.w > w-24:
                x, y = 24, y+40
            placed.append((tool, artwork, x, y))
            names.append(tool['name'])
            x += artwork.w+8
    h = y+54
    s = SVG(w, h, theme, '03 / Tools I work with', ', '.join(names))
    s.rect(1, 1, w-2, h-2, 'bg', 14, 'border')
    s.text(24, 32, '03 / TOOLS I WORK WITH', 11, 'green', 600, spacing='1.4')
    for tool, artwork, x, y in placed:
        node = namespace_ids(ET.fromstring(artwork.finish()), tool['slug']+'-badge-')
        node.set('x', str(x)); node.set('y', str(y))
        s.parts.append(ET.tostring(node, encoding='unicode'))
    return s


def generate(config, data, output):
    for theme in ['dark', 'light']:
        for mobile in [False, True]:
            suffix = theme+('-mobile' if mobile else '')+'.svg'
            hero(theme, mobile).save(output/'assets/hero'/('hero-'+suffix))
            panel_header(theme, mobile).save(output/'assets/projects'/('header-'+suffix))
            for index, project in enumerate(config['projects']):
                project_row(project, index, theme, mobile, last=index == len(config['projects'])-1).save(output/'assets/projects'/(project['slug']+'-'+suffix))
            tools_panel(config, theme, mobile).save(output/'assets/stack'/('tools-'+suffix))
    for group in config['tools']:
        for tool in group['items']:
            badge(tool).save(output/'assets/stack'/f'{tool["slug"]}.svg')
