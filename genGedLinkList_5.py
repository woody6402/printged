import sys
import re
import traceback

from datetime import datetime, timedelta, date
import statistics
import argparse

persons = {}
families = {}

def xx_date(d, g = False):

    if d == datetime.min.date() or d == None:
        return "unknown"
        
    if g:
       return d.strftime("%Y") + " (geschätzt)"

    # Formatieren des datetime-Objekts in das gewünschte Ausgabeformat DD.MM.YYYY
    return d.strftime("%d.%m.%Y")

    
def get_children_of_person(persons, families, person_id):
    # Finden der Familie(n), in denen die Person als Vater oder Mutter aufgeführt ist
    children = []
    partners = []
    # Überprüfen, ob die Person als Vater in irgendeiner Familie aufgeführt ist
    for family_id, family in families.items():
        if family['husb'] == person_id or family['wife'] == person_id:
            # Füge die Kinder dieser Familie zur Liste der Kinder hinzu
            children.extend(family['children'])
        if family['husb'] == person_id:
            partners.append(family['wife'])
        if family['wife'] == person_id:
            partners.append(family['husb'])
            
    
    #print(person_id, children)    

    return children,partners



def parse_date(date_string):
    # Normalisiert das Datum, indem gängige Abkürzungen und unvollständige Daten behandelt werden
    date_string = date_string.strip().upper()
    
    # Versuche verschiedene Formate zu parsen
    date_formats = [
        "%d %b %Y",  # Tag Monat Jahr
        "%b %Y",     # Monat Jahr
        "%Y"         # Nur Jahr
    ]
    
    for fmt in date_formats:
        try:
            return datetime.strptime(date_string, fmt).date()
        except ValueError:
            continue
    
    # Prüfe auf spezielle Präfixe wie 'BEF' und 'AFT' und handle sie entsprechend
    if 'BEF' in date_string:
        year = re.search(r'\d{4}', date_string)
        if year:
            return datetime(int(year.group()) - 1, 12, 31).date()  # Tag vor dem Jahr
    elif 'AFT' in date_string:
        year = re.search(r'\d{4}', date_string)
        if year:
            return datetime(int(year.group()) + 1, 1, 1).date()  # Tag nach dem Jahr
    elif 'ABT' in date_string or 'EST' in date_string:
        year = re.search(r'\d{4}', date_string)
        if year:
            return datetime(int(year.group()), 6, 15).date()  # Geschätzte Mitte des Jahres

    # Wenn keine gültigen Daten gefunden wurden, verwende das minimale Datum
    return datetime.min.date()

# ------------------

def xx_birthEst(id1, id2, y, family):

    if family[id1] and (persons[family[id1]]['birth_date'] is None or persons[family[id1]]['birth_date'] == datetime.min.date()):
        if family[id2] and (persons[family[id2]]['birth_date'] is not None and persons[family[id2]]['birth_date'] != datetime.min.date()):
            print(persons[family[id1]]['name'])
            persons[family[id1]]['birth_date'] = persons[family[id2]]['birth_date'] + timedelta(days=365 * y) 
            persons[family[id1]]['is_estimated'] = True
            return True               

    return False

def xx_2day(id):
    if id == None or persons[id]['birth_date'] == None:
        return  datetime.min.date()
    
    return persons[id]['birth_date']

def estimate_parents_birth_dates(persons, families):
    # Angenommenes minimales und maximales Elternalter zum Zeitpunkt der Geburt eines Kindes
    min_parent_age = 22
    max_parent_age = 30
    changes_made = False
    
    # Durchgehe alle Familien, um Geburtsdaten der Eltern basierend auf Kindern zu schätzen
    for family_id, family in families.items():
        children_birth_dates = [persons[child_id]['birth_date'] for child_id in family['children'] if persons[child_id]['birth_date'] is not None]
        if children_birth_dates:
            youngest_child_birth_date = min(children_birth_dates)

            # Schätze Geburtsdatum des Vaters, wenn nicht vorhanden
            if family['husb'] and (persons[family['husb']]['birth_date'] is None or persons[family['husb']]['birth_date'] == datetime.min.date()):
                estimated_birth_date_husb = youngest_child_birth_date - timedelta(days=365 * max_parent_age)
                persons[family['husb']]['birth_date'] = estimated_birth_date_husb
                persons[family['husb']]['is_estimated'] = True
                changes_made = True
                
            # Schätze Geburtsdatum der Mutter, wenn nicht vorhanden
            if family['wife'] and (persons[family['wife']]['birth_date'] is None or persons[family['wife']]['birth_date'] == datetime.min.date()):
                estimated_birth_date_wife = youngest_child_birth_date - timedelta(days=365 * (min_parent_age + len(children_birth_dates *3) ))
                persons[family['wife']]['birth_date'] = estimated_birth_date_wife
                persons[family['wife']]['is_estimated'] = True
                changes_made = True
                
        for child_id in family['children']:
            if persons[child_id]['birth_date'] is None or persons[child_id]['birth_date'] == datetime.min.date():
                print("*", persons[child_id]['name']) 
                maxd = max( xx_2day(family['wife']),xx_2day(family['husb']))
                
                if maxd != datetime.min.date():
                    persons[child_id]['birth_date'] = maxd + timedelta(days=365 * min_parent_age)
                    persons[child_id]['is_estimated'] = True
                    changes_made = True

        changes_made = changes_made or xx_birthEst('husb','wife', -5, family)
        changes_made = changes_made or xx_birthEst('wife', 'husb', 5, family)

    return changes_made


         
def extract_data(gedcom_file, output_html):
    try:
        with open(gedcom_file, 'r', encoding='utf-8', errors="replace") as file:
            lines = file.readlines()

        current_person_id = None
        current_family_id = None
        is_birth = False
        is_death = False
        
        for line in lines:
            #print(line)
            line = line.strip()
            if not line:  # Überspringe leere Zeilen
                continue
            
            parts = line.split()
            if not parts:  # Sicherstellen, dass 'parts' nicht leer ist
                continue
            
            tag = parts[1] if len(parts) > 1 else ''

            
            if parts[0] == '0':
                if 'INDI' in parts:
                    current_person_id = parts[1].strip('@')
                    persons[current_person_id] = {
                            'name': None, 
                            'birth_date': None, 'birth_place': None, 'is_estimated': False,
                            'death_date': None, 'death_place': None, 
                            'links': [], 
                            'famc': None,                             
                            'education': [], 'occupation': [] 
                            }
                    current_family_id = None  # Stelle sicher, dass die Familie-ID zurückgesetzt wird
                elif 'FAM' in parts:
                    current_family_id = parts[1].strip('@')
                    families[current_family_id] = {'husb': None, 'wife': None, 'children': []}
                    current_person_id = None  # Stelle sicher, dass die Personen-ID zurückgesetzt wird

            elif parts[0] == '1':
                if tag == 'NAME' and current_person_id:
                    persons[current_person_id]['name'] = ' '.join(parts[2:]).replace('/', '')
                    if persons[current_person_id]['name'] == "":
                        persons[current_person_id]['name'] ="unbekannt"
                elif tag == 'BIRT':
                    is_birth = True
                elif tag == 'DEAT':
                    is_death = True
                    is_birth = False
                elif tag in ['HUSB', 'WIFE', 'CHIL', 'FAMC']:
                    is_birth = is_death = False
                    if tag == 'FAMC' and current_person_id:
                        persons[current_person_id]['famc'] = parts[2].strip('@')
                    elif tag == 'HUSB' and current_family_id:
                        families[current_family_id]['husb'] = parts[2].strip('@')
                    elif tag == 'WIFE' and current_family_id:
                        families[current_family_id]['wife'] = parts[2].strip('@')
                    elif tag == 'CHIL' and current_family_id:
                        families[current_family_id]['children'].append(parts[2].strip('@'))
                elif tag == 'OCCU' and current_person_id:
                        occupation = ' '.join(parts[2:])  # Beruf aus der Zeile extrahieren
                        persons[current_person_id]['occupation'].append(occupation)  # Beruf zur Liste hinzufügen
                elif tag == 'EDUC' and current_person_id:
                        education = ' '.join(parts[2:])  # Beruf aus der Zeile extrahieren
                        persons[current_person_id]['education'].append(education)  # Beruf zur Liste hinzufügen
                else:
                    is_birth = is_death = False

            elif parts[0] == '2' and tag == 'DATE': 
                date_string = ' '.join(parts[2:])
                if is_birth and current_person_id:
                    persons[current_person_id]['birth_date'] = parse_date(date_string)
                elif is_death and current_person_id:
                    persons[current_person_id]['death_date'] = parse_date(date_string)                
                              
            elif parts[0] == '2' and tag == 'PLAC':
                if is_birth and current_person_id:
                    persons[current_person_id]['birth_place'] = ' '.join(parts[2:]) 
                    is_birth = False
                elif is_death and current_person_id:
                    persons[current_person_id]['death_place'] = ' '.join(parts[2:])
                    is_death = False

            if 'PAGE' in line and ('http://' in line or 'https://' in line):
                link = line.split('PAGE')[1].strip()
                if current_person_id and (link.startswith('http://') or link.startswith('https://')):
                    persons[current_person_id]['links'].append(link)            

            #print(parts[0], tag, is_birth, is_death)

    except Exception:
        # Erweiterte Fehlerinformationen einschließlich Zeilennummer und Traceback
        
        exc_type, exc_value, exc_traceback = sys.exc_info()
        print("Ein Fehler ist aufgetreten:")
        traceback.print_exception(exc_type, exc_value, exc_traceback)
   
    return
          

def add_iteration():
            
    # Schleife zum iterativen Schätzen der Geburtsdaten
    changes = True
    while changes:
        changes = estimate_parents_birth_dates(persons, families)

    # Hier können weitere Funktionen zur Datenverarbeitung aufgerufen werden
    sorted_person_ids = sorted(persons.keys(), key=lambda x: persons[x]['birth_date'] if persons[x]['birth_date'] else datetime.min.date(),reverse=True)

    return sorted_person_ids

def in_year_range(bd):
    if bd is None or bd == datetime.min.date():
        return False  # kein Datum -> fällt raus (oder hier True, wenn du 'unknown' separat willst)
    if args.from_year is not None and bd.year < args.from_year:
        return False
    if args.to_year is not None and bd.year > args.to_year:
        return False
    return True

def id_in_range(pid):
    bd = persons.get(pid, {}).get("birth_date")
    return in_year_range(bd)    
    


def id_ort_ok(pid: str) -> bool:
    if not args.ort:
        return True

    needles = [o.casefold() for o in args.ort if o]
    p = persons.get(pid, {})

    # Keys ggf. anpassen:
    haystacks = [
        p.get("birth_place", ""),
        p.get("death_place", ""),
        p.get("marriage_place", ""),
    ]
    text = " | ".join((h or "") for h in haystacks).casefold()

    return any(n in text for n in needles)
    
    
def generate_html(sorted_person_ids):

    with open(output_html, 'w', encoding='utf-8') as file:

        file.write('<!DOCTYPE html>\n')
        file.write('<html lang="de">\n')
        file.write('<head>\n')
        file.write('<meta charset="UTF-8">\n')
        file.write('<title>Ahnenbaum</title>\n')
        file.write('</head>\n')
        file.write('<body>\n')
        file.write('<!DOCTYPE html>\n')
        file.write('<html lang="de">\n')
        file.write('<head>\n')
        file.write('<meta charset="UTF-8">\n')
        file.write('<title>Ahnenbaum</title>\n')
        file.write('</head>\n')
        file.write('<h1>Familien und Vorfahren</h1>\n')
        file.write('<ul>\n')

        for p in (1, 2):
            prev_century = None

            if p == 1:
                # Precompute nur für p==1 (da gibt's Jahre)
                centuries = []
                for person_id in sorted_person_ids:
                    bd = persons[person_id].get('birth_date')
                    if not in_year_range(bd) or not id_ort_ok(person_id):
                        continue
                    c = (bd.year - 1)//100 + 1
                    if not centuries or centuries[-1] != c:
                        centuries.append(c)
                century_pos = {c: i for i, c in enumerate(centuries)}
            else:
                wrote_unknown_header = False  # nur einmal schreiben

            for person_id in sorted_person_ids:
                person = persons[person_id]
                bd = person.get('birth_date')

                if p == 1:
                    bd = person.get('birth_date')
                    if not in_year_range(bd) or not id_ort_ok(person_id):
                        continue

                    century = (bd.year - 1)//100 + 1
                    if century != prev_century:
                        i = century_pos[century]
                        up   = f'<a href="#c{centuries[i-1]}">↑</a>' if i > 0 else ''
                        down = f'<a href="#c{centuries[i+1]}">↓</a>' if i + 1 < len(centuries) else ''
                        file.write(f'</ul><H2><li id="c{century}"><hr><b>{century}. Jahrhundert</b> {up} {down}</li>\n</H2><ul>')
                        prev_century = century

                else:  # p == 2 (alte Logik: nur ohne Geburtsdatum)
                    if not (bd is None or bd == datetime.min.date()):
                        continue
                    if not wrote_unknown_header:
                        file.write('</ul><H2><li id="c_unknown"><hr><b>Geburtsdatum unbekannt</b></li>\n</H2><ul>')
                        wrote_unknown_header = True

                # ... hier kommt dann wie bisher deine Ausgabe der Person (file.write für den Eintrag)



 
                childs, partners = get_children_of_person(persons, families, person_id)
                
                birth_info = xx_date(person['birth_date'], person['is_estimated'])
                birth_place = f" in {person['birth_place']}" if person['birth_place'] else ""
                       
                file.write(f'<li id="{person_id}">{person["name"]}<ul><li>Geburt: {birth_info}{birth_place}</li>\n')    

                if person["death_date"]:
                    dd = xx_date(person["death_date"])
                    dp = f"in {person['death_place']}" if person["death_place"] != None else ""
                    file.write(f'<li>Gestorben: {dd} {dp}</li>\n')
                    # Berechnung des Alters beim Tod, wenn Geburts- und Todesdatum vorhanden sind
                    if person["birth_date"] and person["death_date"]:
                        age_at_death = person["death_date"].year - person["birth_date"].year - ((person["death_date"].month, person["death_date"].day) < (person["birth_date"].month, person["birth_date"].day))
                        
                        file.write(f'<li>Alter: {age_at_death} Jahre</li>\n')

                educations = ", ".join(person["education"]) if person["education"] else ""
                occupations = ", ".join(person["occupation"]) if person["occupation"] else "unbekannt"
                
                if educations != "" :
                    educations += " - "
                file.write(f'<li>Ausbildung und Berufe: {educations}{occupations}</li>\n')
                
            
                #file.write(f'<li id="{person_id}">{person["name"]} - Born: {person["birth_date"]}<ul>\n')
                if person['famc'] and person['famc'] in families:
                    fam = families[person['famc']]
                    if fam['husb'] and fam['husb'] in persons and id_ort_ok(fam['husb']):
                        file.write(f'<li>Vater: <a href="#{fam["husb"]}">{persons[fam["husb"]]["name"]}</a></li>\n')
                    if fam['wife'] and fam['wife'] in persons and id_ort_ok(fam['wife']):
                        file.write(f'<li>Mutter: <a href="#{fam["wife"]}">{persons[fam["wife"]]["name"]}</a></li>\n')
               
                    # Liste der Kinder
                    if 'children' in fam and len(fam['children']) > 1:
                        file.write('<li>Geschwister:\n<ul>\n')  # Starten einer neuen Liste für Kinder
                        for child_id in fam['children']:
                            if child_id in persons and id_in_range(child_id) and id_ort_ok(child_id):
                                if child_id != person_id:
                                    file.write(f'<li><a href="#{child_id}">{persons[child_id]["name"]}</a></li>\n')
                        file.write('</ul>\n</li>\n')  # Schließen der Kinderliste
                    
                
                if len(partners) > 0:
                    file.write('<li>Partner:\n<ul>\n')  # Starten einer neuen Liste für Kinder
                    for p_id in partners:
                        if p_id in persons and id_in_range(p_id) and id_ort_ok(p_id):                            
                            file.write(f'<li><a href="#{p_id}">{persons[p_id]["name"]}</a></li>\n')
                    file.write('</ul>\n</li>\n')  # Schließen der Kinderliste   
                
                if len(childs) > 0:
                    file.write('<li>Kinder:\n<ul>\n')  # Starten einer neuen Liste für Kinder
                    for child_id in childs:
                        if child_id in persons and id_in_range(child_id) and id_ort_ok(child_id):                                
                            file.write(f'<li><a href="#{child_id}">{persons[child_id]["name"]}</a></li>\n')
                    file.write('</ul>\n</li>\n')  # Schließen der Kinderliste                       

                    
                #for link in person['links']:
                #    file.write(f'<li>xxxx    <a href="{link}" target="_blank">{link}</a></li>\n')
                    #file.write(f'<li><a href="{link}" target="_blank">{link}</a></li>\n')    

                 # Beginn der Unterliste für Links
                if person['links']:
                    file.write('<li>Dokumente:</li><ul>')  # Start a new list for links inside the person's list item
                    for link in person['links']:
                        file.write(f'<li><a href="{link}" target="_blank">{link}</a></li>\n')
                    file.write('</ul>\n')  # Close the list for links

                    
                file.write('</ul></li>\n')
                
            if p==1:
                file.write('\n<br> ... unbekanntes Geburtsdatum\n<br><br>')          
        
        file.write('</ul>\n')
        file.write('</body>\n')
        file.write('</html>\n')

    print(f"HTML-Datei wurde erfolgreich erstellt: {output_html}")
    
    return
    

        
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("gedcom", help="Input GEDCOM file")
    parser.add_argument("--from-year", type=int, default=None,
                        help="Nur Personen ab diesem Geburtsjahr anzeigen (inkl.)")
    parser.add_argument("--to-year", type=int, default=None,
                        help="Nur Personen bis zu diesem Geburtsjahr anzeigen (inkl.)")
    parser.add_argument("-o", "--output", default=None,
                        help="Output HTML Datei (z.B. out.html)")
    parser.add_argument("--ort", action="append", default=[],
                        help="Ortfilter (Substring). Kann mehrfach angegeben werden: --ort Baden --ort Wien")

    if len(sys.argv) < 2:
        parser.print_help()
        sys.exit(1)

    args = parser.parse_args()
                          
    gedcom_file = args.gedcom        
    output_html = args.output or (os.path.splitext(sp)[0] + ".html")

    extract_data(gedcom_file, output_html)
    sp = add_iteration()
    generate_html(sp)
            
   

