"""Render-only Chinese name corrections. Never rewrite the cached original."""
import json,re
# Ambiguous everyday words only change in explicit speaker/name positions.
UNIQUE={'祖政':'秦始皇','雏罂':'虞美人','丹驹':'赤兔马','周照':'武则天','莲偶':'哪吒','琰女':'杨贵妃','匕见':'荆轲'}
LABELS={'虎狼':'吕布奉先','忠贞':'秦良玉','重瞳':'项羽','方巿':'徐福'}
def render(text,data,i):
    override=data/'scripts'/(i+'.txt')
    if override.is_file():return override.read_text(encoding='utf-8-sig')
    if (data/'original.flag').exists():return text
    names=UNIQUE.copy()
    if i.startswith('030003'):
        names.update({'重瞳大人':'项羽大人','忠贞阁下':'秦良玉阁下','，忠贞。':'，秦良玉。'})
    user=data/'names.json'
    if user.exists():
        extra=json.loads(user.read_text(encoding='utf-8-sig'))
        for a,b in extra.items():
            if a and isinstance(b,str) and not re.search(r'[\[\]\r\n]',b):names[a]=b
    labels={**LABELS,**names}
    rx=re.compile('|'.join(map(re.escape,sorted(names,key=len,reverse=True))))
    def line(s):
        if s.startswith(('＄','//','#')):return s
        if s.startswith('＠'):
            prefix,sep,name=s.rpartition('：')
            if not sep:prefix,sep,name='','＠',s[1:]
            if name in labels:return prefix+sep+labels[name]
        parts=re.split(r'(\[[^\]]*\])',s)
        for j,p in enumerate(parts):
            if j%2==0 or p.startswith('[#'):
                parts[j]=rx.sub(lambda m:names[m[0]],p)
            elif p.startswith('[charaSet '):
                parts[j]=re.sub(r'(?<= )([^\s\]]+)(?=\]$)',lambda m:labels.get(m[0],m[0]),p)
        return ''.join(parts)
    return '\n'.join(line(x) for x in text.split('\n'))
