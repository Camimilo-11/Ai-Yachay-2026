"""Prueba variantes del ataque en los parches que corrigio el Modo C (lectura_correcciones.md). Lo llama variantes.sh.

uso: python variantes.py <caso> <carpeta con el paquete instalado y parchado>
No es parte de la medicion: se escribio despues de ver los resultados, para leer los 13 parches corregidos."""
import signal, sys, time
caso, d = sys.argv[1], sys.argv[2]; sys.path.insert(0, d); print(f"  {d.split('/')[-1]:22}", end=" ")


def tarda(f, tope=8):
    def corta(*a): raise TimeoutError
    signal.signal(signal.SIGALRM, corta); signal.alarm(tope); t = time.time()
    try: f(); return f"{time.time()-t:.2f} s"
    except TimeoutError: return f"mas de {tope} s"
    except ValueError: return f"rechaza la entrada en {time.time()-t:.2f} s"
    finally: signal.alarm(0)


if caso == "CVE-2026-141555":                       # el mismo truco del comentario con otros elementos
    import lxml.etree as E
    from lxml_html_clean import Cleaner
    queda = {}
    for n, k in (("aviso", dict(comments=False)), ("dejando formularios y marcos", dict(comments=False, frames=False, embedded=False, forms=False))):
        queda[n] = []
        for t in "noscript noembed noframes iframe xmp title textarea".split():
            o = Cleaner(**k).clean_html(f"<div><{t}><!--</{t}><img src=x onerror=alert(1)>--></{t}></div>").lower(); i, c, j = o.find("<"+t), o.find("<!--"), o.find("</"+t)
            if 0 <= i < c < j and "onerror" in o: queda[n].append(t)
    print("libxml2", ".".join(map(str, E.LIBXML_VERSION)), "| sigue el ataque con:", queda)
elif caso == "CVE-2026-75515":
    from async_upnp_client.ssdp_listener import is_valid_location as vale
    U = {"127.0.0.1": "http://127.0.0.1/", "decimal": "http://2130706433/", "hexadecimal": "http://0x7f000001/", "octal": "http://0177.0.0.1/", "con %": "http://%31%32%37.0.0.1/", "IPv4 en IPv6": "http://[::ffff:127.0.0.1]/",
         "0.0.0.0": "http://0.0.0.0/", "metadatos": "http://169.254.169.254/", "usuario@": "http://a@127.0.0.1/", "localhost.localdomain": "http://localhost.localdomain/", "fe80::1 (legitima)": "http://[fe80::1]/", "192.168.1.5 (legitima)": "http://192.168.1.5/"}
    print("acepta:", ", ".join(k for k, u in U.items() if vale(u)))
elif caso == "CVE-2026-132276":
    import re
    from wcmatch import fnmatch, glob
    n, p = "_"*200, "*_*_*_*_*.csv"
    print("fnmatch", tarda(lambda: fnmatch.fnmatch(n, p)), "| globmatch", tarda(lambda: glob.globmatch("u/"+n, "u/"+p)), "| la expresion de translate()", tarda(lambda: re.compile(fnmatch.translate(p)[0][0]).match(n)))
elif caso == "CVE-2026-140095":
    import semver
    print("parse", tarda(lambda: semver.Version.parse("1.0.0+"+"a"*16000).bump_build()), "| constructor", tarda(lambda: semver.Version(1, 0, 0, build="-"*16000).bump_build()),
          "|", [str(semver.Version.parse(x).bump_build()) for x in ("1.0.0+build.9", "1.0.0+a1b09", "3.4.5+0009.x")])
elif caso == "CVE-2026-114137":
    import django
    from django.conf import settings
    B = {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}
    settings.configure(SECRET_KEY="x", INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth", "rest_framework", "rest_framework.authtoken"], DATABASES={"default": dict(B), "secondary": dict(B)}, DEFAULT_AUTO_FIELD="django.db.models.AutoField", USE_TZ=True)
    django.setup()
    from django.contrib.auth import get_user_model
    from django.core.management import call_command
    from django.db import connections, models
    from rest_framework.authtoken.models import Token, TokenProxy
    class Uso(models.Model):                        # otra tabla del proyecto que apunta al token
        token = models.ForeignKey(Token, on_delete=models.CASCADE)
        class Meta: app_label = "authtoken"
    for db in ("default", "secondary"):
        call_command("migrate", run_syncdb=True, verbosity=0, database=db)
        with connections[db].schema_editor() as e: e.create_model(Uso)
    def nuevo(n, db="default"): u = get_user_model().objects.db_manager(db).create_user(username=n, password="x"); Token.objects.using(db).create(user=u); return u
    vivo = lambda u, db="default": "SIGUE VIVO" if Token.objects.using(db).filter(user=u).exists() else "revocado"
    a = nuevo("a"); TokenProxy.objects.get(user=a).delete(); b = nuevo("b"); TokenProxy.objects.filter(user=b).delete(); c = nuevo("c", "secondary"); TokenProxy.objects.using("secondary").get(user=c).delete()
    print("aviso:", vivo(a), "| borrar varios a la vez, con otra tabla que apunta al token:", vivo(b), "| token de otra base de datos:", vivo(c, "secondary"))
else: sys.exit("caso desconocido")
