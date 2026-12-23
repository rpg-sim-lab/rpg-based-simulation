import ast, sys, subprocess, re, collections
sys.path.insert(0,".")
from src.core.items import ItemRegistry
hard=set(ItemRegistry._items)
import src.core.registries
content=set(ItemRegistry._items)
ten=hard-content
import pathlib
hits=collections.defaultdict(list)
# ids in neither table: literals in item positions (ItemStack / item_id= / yields_item= / items_add)
for p in pathlib.Path("tests").rglob("*.py"):
    try: t=ast.parse(p.read_text())
    except Exception as e: print("PARSE",p,e); continue
    for n in ast.walk(t):
        if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value in ten-{"gold"}: hits[(str(p),n.value,"ten")].append(n.lineno)
        if isinstance(n,ast.Call):
            f=n.func.id if isinstance(n.func,ast.Name) else getattr(n.func,"attr","")
            vals=[]
            if f in("ItemStack","rank_item","can_add_item","food_hunger_recovery","should_replace","stack") and n.args: vals+=n.args[:2] if f in("should_replace","can_add_item") else n.args[:1]
            vals+=[k.value for k in n.keywords if k.arg in("item_id","yields_item","output_item","output_item_id")]
            for v in vals:
                if isinstance(v,ast.Constant) and isinstance(v.value,str) and v.value not in content:
                    if v.value in ten and v.value!="gold": continue
                    hits[(str(p),v.value,"gold-item" if v.value=="gold" else "neither")].append(n.lineno)
for (p,v,k),l in sorted(hits.items(),key=lambda x:(x[0][2],x[0][0])): print(k,p,v,sorted(set(l)),sep="\t")
