
import ast

def clean_content(content_str):
    if not content_str:
        return ""
    try:
        if content_str.startswith("b'") or content_str.startswith('b"'):
            byte_content = ast.literal_eval(content_str)
            if isinstance(byte_content, bytes):
                return byte_content.decode('utf-8', errors='replace')
    except Exception as e:
        print(f"Error: {e}")
    return content_str

bad_line_content = 'b"\\n\\nSalon des humoristes\\n\\nLe Salon des humoristes est une manifestation artistique fran\\xc3\\xa7aise, cr\\xc3\\xa9\\xc3\\xa9e \\xc3\\xa0 Paris en 1907.\\n\\nHistoire\\n\\nLe Salon des humoristes, ouvert \\xc3\\xa0 tous les caricaturistes et dessinateurs, fut imagin\\xc3\\xa9 par F\\xc3\\xa9lix Juven, directeur du journal Le Rire, qui cr\\xc3\\xa9a l\'association \\xc2\\xab\\xc2\\xa0Les Humoristes\\xc2\\xa0\\xc2\\xbb avec Jean Valmy-Baysse et la Soci\\xc3\\xa9t\\xc3\\xa9 des dessinateurs humoristiques, fond\\xc3\\xa9e en 1904 par Charles L\\xc3\\xa9andre et Louis Morin, et qui avait organis\\xc3\\xa9 son premier salon en avril 1905 au Palais des modes avec une affiche sign\\xc3\\xa9e Jean-Louis Forain, puis deux autres. Le Salon de la Soci\\xc3\\xa9t\\xc3\\xa9 des dessinateurs humoristiques fusionne en 1907 avec celui fond\\xc3\\xa9 par Juven.\nLe premier Salon des humoristes se tient \\xc3\\xa0 Paris du 25 mai au 30 juin 1907 au Palais des glaces des Champs-\\xc3\\x89lys\\xc3\\xa9es.\nLe comit\\xc3\\xa9 artistique organisateur se composait de 22 membres\\xc2\\xa0: Ferdinand Bac, Leonetto Cappiello, Caran d\'Ache, Jules Ch\\xc3\\xa9ret, Andr\\xc3\\xa9 Devambez, Abel Faivre, Albert Guillaume, Charles Huard, Jeanniot, Job, Charles L\\xc3\\xa9andre, Lucien M\\xc3\\xa9tivet, Louis Morin, Maurice Neumont, Georges Redon, Albert Robida, Auguste Roubille, Sem, Steinlen, Abel Truchet, Louis Vallet, Willette. L\'affiche de lancement fut con\\xc3\\xa7ue par Henri Gouss\\xc3\\xa9.\nDurant la Premi\\xc3\\xa8re Guerre mondiale, le salon maintient son rythme annuel, investissant la Galerie La Bo\\xc3\\xa9tie. En 1915, la Soci\\xc3\\xa9t\\xc3\\xa9 des dessinateurs humoristes, pr\\xc3\\xa9sid\\xc3\\xa9e par Jean-Louis Forain, fusionne avec la Soci\\xc3\\xa9t\\xc3\\xa9 des artistes humoristes, fond\\xc3\\xa9e par Abel Faivre en 1910. Le salon est itin\\xc3\\xa9rant en 1916, s\'ouvrant \\xc3\\xa0 Niort en septembre pour se prolonger \\xc3\\xa0 La Rochelle, Poitiers, Angers, Bordeaux.  \nApr\\xc3\\xa8s 1918, la Soci\\xc3\\xa9t\\xc3\\xa9 des dessinateurs humoristes utilise le salon comme son principal \\xc3\\xa9v\\xc3\\xa9nement phare, \\xc3\\xa9ditant notamment un cahier dessin\\xc3\\xa9 intitul\\xc3\\xa9 Les Humoristes entre 1924 et 1929. En 1920, en r\\xc3\\xa9action \\xc3\\xa0 cet \\xc3\\xa9v\\xc3\\xa9nement jug\\xc3\\xa9 vieillot, Devambez et Gus Bofa lance le Salon de l\'araign\\xc3\\xa9e.\nLe Salon des humoristes maintient ses expositions durant l\'Occupation\\xc2\\xa0: le 34\\xe1\\xb5\\x89, s\'est tenu en f\\xc3\\xa9vrier-mars 1941 au 19 rue Royale\\xc2\\xa0: \\xc3\\xa0 cette adresse, on trouve encore la trace d\'une \\xc3\\xa9dition en 1947, la 40\\xe1\\xb5\\x89, avec une affiche sign\\xc3\\xa9e Francisque Poulbot.\nLa Soci\\xc3\\xa9t\\xc3\\xa9 des dessinateurs humoristes continua de son c\\xc3\\xb4t\\xc3\\xa9 \\xc3\\xa0 organiser des \\xc3\\xa9v\\xc3\\xa9nements dans les ann\\xc3\\xa9es 1950-1970."'

print(f"Original: {bad_line_content[:50]}...")
cleaned = clean_content(bad_line_content)
print(f"Cleaned: {cleaned[:50]}...")
print(f"Is cleaned equal to original? {cleaned == bad_line_content}")
