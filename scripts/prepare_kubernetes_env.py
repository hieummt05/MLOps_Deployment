"""Prepare local env contents. Never print credentials."""
import os
from urllib.parse import quote
from tempfile import NamedTemporaryFile

def update_lines(text, values):
    seen=set()
    output=[]
    for line in text.splitlines():
        key=line.partition("=")[0].strip()
        if key in values:
            if key in seen:
                raise ValueError("Duplicate key: "+key)
            line=key+"="+values[key]
            seen.add(key)
        output.append(line)
    output.extend(k+"="+v for k,v in values.items() if k not in seen)
    return "\n".join(output)+"\n"

def prepare_contents(root,pg,mysql):
    if any(not s or not s.isprintable() or s!=s.strip() for s in (pg,mysql)):
        raise ValueError("Invalid password format")
    backend=root/"backend/.env"
    database=root/"k8s/.env.database"
    for p in (backend,database):
        if p.is_symlink():
            raise ValueError("Refusing symlink")
    return {
        backend:update_lines(backend.read_text(),dict(
            DATABASE_URL=f"postgresql://postgres:{quote(pg,safe='')}@postgres:5432/mlops_auth",
            MYSQL_URL=f"mysql+pymysql://root:{quote(mysql,safe='')}@mysql-hitl:3306/hitl_audit")),
        database:update_lines(database.read_text() if database.exists() else "",
            dict(POSTGRES_PASSWORD=pg,MYSQL_ROOT_PASSWORD=mysql))
    }

def write_private(path, content):
    if path.is_symlink():
        raise ValueError("Refusing symlink")
    with NamedTemporaryFile(dir=path.parent,mode="w",delete=False) as f:
        f.write(content)
    os.replace(f.name,path)
