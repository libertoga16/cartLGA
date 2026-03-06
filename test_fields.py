import sys
sys.path.append("/usr/lib/python3/dist-packages")
import odoo
odoo.tools.config.parse_config(['-c', '/etc/odoo/odoo.conf', '-d', 'cartLGA']) # Fake a db
print("Done")
