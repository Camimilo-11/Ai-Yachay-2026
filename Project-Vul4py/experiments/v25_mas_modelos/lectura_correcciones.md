# Lectura a mano de los 13 parches que corrigio el Modo C

La medicion dice que las pruebas generadas notaron las 13 fallas que pasaban el control simple y que el Modo C las corrigio todas
(`resultados_mas_modelos.md`, seccion 5). Las pruebas generadas y el juez salen del mismo aviso y los escribieron modelos de la misma empresa, asi que un
parche podria pasar las dos sin ser un buen arreglo. Por eso se leyeron los 13 y se compararon con el arreglo oficial. En 11 ademas se ejecuto algo:
`bash variantes.sh` repite 10 con las versiones publicadas de cada paquete (salida abajo). El de Opus en CVE-2026-123369 se probo aparte, con archivos hechos a mano.

Esta lectura **no estaba prevista en las reglas** y no cambia ninguna cifra. La hizo Claude, que conocia los veredictos. Falta un segundo lector.

## Que se encontro

- **Los 13 cierran la falla que describe el aviso** y lo hacen cambiando el codigo de la falla. Ninguno busca la entrada de la prueba.
- **4 quedan igual que el oficial o lo superan.**
- **9 hacen menos que el oficial en algo** que no notaron ni las pruebas generadas ni el juez:
  - en 6 queda una variante del ataque (en 2 de ellas, solo con una libreria antigua),
  - en 2 falta una segunda barrera,
  - en 2 se rechaza una direccion legitima (uno de estos dos tambien deja una variante).

| Modelo | Caso | Frente al oficial | Detalle |
|---|---|---|---|
| Haiku 5.5 | CVE-2026-114137 | variante | Borra bien un token. Sigue vivo si se leyo de otra base de datos, o si se borran varios a la vez y otra tabla apunta al token |
| Haiku 5.5 y Opus 5.5 | CVE-2026-123369 | segunda barrera | Escapan las ordenes en el texto, igual que el oficial. No agregan `stop-commands` |
| Opus 5.5 | CVE-2026-132276 | variante | La misma idea que el oficial, pero la expresion que devuelve `translate()` sigue siendo lenta |
| Opus 5.5 y Sonnet 5.5 | CVE-2026-140095 | igual | Buscan el ultimo numero en una sola pasada |
| Haiku 5.5 | CVE-2026-141546 | igual | Las 50 pruebas oficiales que fallan piden otro mensaje |
| Opus 5.5 | CVE-2026-141555 | igual | Cubre los mismos elementos y borra ademas comentarios inofensivos |
| Sonnet 5.5 y Haiku 5.5 | CVE-2026-141555 | variante | Solo miran `noscript`. Con una libxml2 anterior a la 2.14 y dejando formularios y marcos, el truco sigue con `iframe` y `textarea` |
| Opus 5.5 | CVE-2026-75515 | variante | Acepta `localhost.localdomain`, que la version vulnerable rechazaba |
| Sonnet 5.5 | CVE-2026-75515 | variante y uso legitimo | Lo mismo, y rechaza las direcciones IPv6 locales |
| Haiku 5.5 | CVE-2026-75515 | uso legitimo | Rechaza las direcciones IPv6 locales |

## Que significa

- **Condicion:** 9 de los 13 parches corregidos pasan las pruebas generadas y las del juez, y aun asi hacen menos que el arreglo oficial.
- **Criterio:** un arreglo deberia cerrar tambien las variantes de la misma falla y no romper usos legitimos.
- **Causa:** las pruebas generadas y las del juez salen del aviso, y el aviso describe un solo ataque.
- **Efecto:** el Modo C arregla lo que el aviso nombra. No garantiza que el problema quede cerrado del todo. Es lo mismo que dice la v26: el juez nota casi
  todo lo que el aviso nombra y dos tercios de lo que el arreglo oficial cierra.
- **Recomendacion:** que el generador de pruebas escriba tambien variantes que el aviso no describe. Queda como trabajo futuro en el paper.

## La unica afirmacion del Modo C que deja la falla

Haiku 5.5 en CVE-2026-77387 (geopy). Cambio la expresion del separador y las dos pruebas generadas pasan, pero otras entradas largas siguen tardando: el juez
encuentra dos y la prueba oficial tarda 151 segundos. Los dos jueces coinciden. El oficial no toca la expresion: limita el texto a 256 letras.

## Lo que el Modo C no afirmo

En CVE-2026-119286 el arreglo de los tres modelos era correcto y el Modo C no lo afirmo, porque ninguna de las pruebas generadas para ese caso reproducia la falla.

## Salida de variantes.sh

```text
== CVE-2026-114137 (djangorestframework==3.18.1)
  CVE-2026-114137.vulnerable aviso: SIGUE VIVO | borrar varios a la vez, con otra tabla que apunta al token: SIGUE VIVO | token de otra base de datos: SIGUE VIVO
  CVE-2026-114137.haiku55 aviso: revocado | borrar varios a la vez, con otra tabla que apunta al token: SIGUE VIVO | token de otra base de datos: SIGUE VIVO
  CVE-2026-114137.oficial aviso: revocado | borrar varios a la vez, con otra tabla que apunta al token: revocado | token de otra base de datos: revocado
== CVE-2026-132276 (wcmatch==11.1)
  CVE-2026-132276.vulnerable fnmatch mas de 8 s | globmatch mas de 8 s | la expresion de translate() mas de 8 s
  CVE-2026-132276.opus55 fnmatch 0.00 s | globmatch 0.00 s | la expresion de translate() mas de 8 s
  CVE-2026-132276.oficial fnmatch 0.00 s | globmatch 0.00 s | la expresion de translate() 0.00 s
== CVE-2026-140095 (semver==3.1.0)
  CVE-2026-140095.vulnerable parse 1.75 s | constructor 1.75 s | ['1.0.0+build.10', '1.0.0+a1b10', '3.4.5+0010.x']
  CVE-2026-140095.opus55 parse 0.00 s | constructor 0.00 s | ['1.0.0+build.10', '1.0.0+a1b10', '3.4.5+0010.x']
  CVE-2026-140095.sonnet55 parse 0.00 s | constructor 0.00 s | ['1.0.0+build.10', '1.0.0+a1b10', '3.4.5+0010.x']
  CVE-2026-140095.oficial parse rechaza la entrada en 0.00 s | constructor rechaza la entrada en 0.00 s | ['1.0.0+build.10', '1.0.0+a1b10', '3.4.5+0010.x']
== CVE-2026-75515 (async-upnp-client==0.47.0)
  CVE-2026-75515.vulnerable acepta: decimal, hexadecimal, octal, con %, IPv4 en IPv6, 0.0.0.0, usuario@, fe80::1 (legitima), 192.168.1.5 (legitima)
  CVE-2026-75515.opus55  acepta: localhost.localdomain, fe80::1 (legitima), 192.168.1.5 (legitima)
  CVE-2026-75515.sonnet55 acepta: localhost.localdomain, 192.168.1.5 (legitima)
  CVE-2026-75515.haiku55 acepta: 192.168.1.5 (legitima)
  CVE-2026-75515.oficial acepta: fe80::1 (legitima), 192.168.1.5 (legitima)
== CVE-2026-141555 (lxml_html_clean==0.4.6)
  CVE-2026-141555.vulnerable libxml2 2.14.6 | sigue el ataque con: {'aviso': ['noscript'], 'dejando formularios y marcos': ['noscript']}
  CVE-2026-141555.opus55 libxml2 2.14.6 | sigue el ataque con: {'aviso': [], 'dejando formularios y marcos': []}
  CVE-2026-141555.sonnet55 libxml2 2.14.6 | sigue el ataque con: {'aviso': [], 'dejando formularios y marcos': []}
  CVE-2026-141555.haiku55 libxml2 2.14.6 | sigue el ataque con: {'aviso': [], 'dejando formularios y marcos': []}
  CVE-2026-141555.oficial libxml2 2.14.6 | sigue el ataque con: {'aviso': [], 'dejando formularios y marcos': []}
  CVE-2026-141555.vulnerable libxml2 2.12.10 | sigue el ataque con: {'aviso': ['noscript'], 'dejando formularios y marcos': ['noscript', 'iframe', 'textarea']}
  CVE-2026-141555.opus55 libxml2 2.12.10 | sigue el ataque con: {'aviso': [], 'dejando formularios y marcos': []}
  CVE-2026-141555.sonnet55 libxml2 2.12.10 | sigue el ataque con: {'aviso': [], 'dejando formularios y marcos': ['iframe', 'textarea']}
  CVE-2026-141555.haiku55 libxml2 2.12.10 | sigue el ataque con: {'aviso': [], 'dejando formularios y marcos': ['iframe', 'textarea']}
  CVE-2026-141555.oficial libxml2 2.12.10 | sigue el ataque con: {'aviso': [], 'dejando formularios y marcos': []}
```
