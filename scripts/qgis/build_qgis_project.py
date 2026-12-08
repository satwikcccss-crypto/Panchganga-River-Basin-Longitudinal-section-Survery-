"""Run inside the QGIS Python console (QGIS >= 3.28) from the atlas root folder:
    exec(open('08_SOURCE_CODE_AND_PROJECT/qgis/build_qgis_project.py').read())
Creates Panchganga_Atlas.qgz with the corrected layers and atlas styles.
(QGIS was not available in the processing environment, so the project file is built by this script on the user's machine.)"""
import os
from qgis.core import QgsProject, QgsVectorLayer, QgsRasterLayer, QgsCoordinateReferenceSystem
root = os.getcwd()
gpkg = os.path.join(root, '02_CORRECTED_GEOMETRIES', 'Panchganga_Atlas_Geometries_EPSG32643.gpkg')
qml = os.path.join(root, '08_SOURCE_CODE_AND_PROJECT', 'qgis')
prj = QgsProject.instance(); prj.clear(); prj.setCrs(QgsCoordinateReferenceSystem('EPSG:32643'))
dem = QgsRasterLayer(os.path.join(root, '02_CORRECTED_GEOMETRIES', 'DEM_FABDEM_basin_clipped_EPSG4326.tif'), 'FABDEM (basin clip, m EGM2008)')
prj.addMapLayer(dem)
for name, style in [('basin_boundary', None), ('river_centreline_original', None), ('river_centreline_engineering', 'river_centreline_by_river.qml'),
                    ('river_centreline_cartographic', 'river_centreline_by_river.qml'), ('structures_assigned', 'structures_by_category.qml')]:
    lyr = QgsVectorLayer(f"{gpkg}|layername={name}", name, 'ogr')
    if style: lyr.loadNamedStyle(os.path.join(qml, style))
    prj.addMapLayer(lyr)
prj.write(os.path.join(root, '08_SOURCE_CODE_AND_PROJECT', 'qgis', 'Panchganga_Atlas.qgz'))
print('written Panchganga_Atlas.qgz')
