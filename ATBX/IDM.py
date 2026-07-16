import arcpy, os

# Private internal tool variables
DASYMETRIC_ESTIMATE   = "Dasymetric_Estimate"
WEIGHTED_AREA         = "Weighted_Area"

# Assign names to parameters from class parameters parameter.
source_statistic_geometry   = arcpy.GetParameter(0)
source_geometry_id          = arcpy.GetParameter(1)
source_statistic            = arcpy.GetParameter(2)
ancillary_geometry          = arcpy.GetParameter(3)
ancillary_density           = arcpy.GetParameter(4)
output_dasymetric_mapping   = arcpy.GetParameterAsText(5)

"""The core logic of the tool."""

# Intersect source statistic geometry with ancillary density geometry
arcpy.SetProgressorLabel("Intersecting source statistic geometry with ancillary density geometry..")
intersect = arcpy.analysis.Intersect(
    [source_statistic_geometry,
    ancillary_geometry],
    r"memory\intersect"
)

# Find the weighed area of intersected features based on anciallary weighting scheme
arcpy.SetProgressorLabel("Weighting intersected features based on anciallary densities..")
arcpy.management.AddField(intersect, WEIGHTED_AREA, "DOUBLE")
arcpy.management.CalculateField(
    intersect,
    WEIGHTED_AREA,
    f"!{ancillary_density}! * !SHAPE.AREA!"
)
sum_weighted_area = arcpy.analysis.Statistics(
    intersect, 
    r"in_memory\sum_weighted_area",
    [[WEIGHTED_AREA, "SUM"]],
    source_geometry_id
)
arcpy.management.JoinField(
    intersect,
    source_geometry_id,
    sum_weighted_area,
    source_geometry_id,
    [f"SUM_{WEIGHTED_AREA}"]
)

# Calculate intelligent dasymetric mapping estimate
arcpy.SetProgressorLabel("Calculating intelligent dasymetric mapping estimate..")
arcpy.management.AddField(intersect, DASYMETRIC_ESTIMATE, "DOUBLE")
arcpy.management.CalculateField(
    intersect,
    DASYMETRIC_ESTIMATE,
    f"!{source_statistic}! * (!{WEIGHTED_AREA}! / !SUM_{WEIGHTED_AREA}!)"
)

""" Set output of tool """

# Write output dasymetric mapping features
arcpy.SetProgressorLabel("Writing output dasymetric mapping features..")
#Specify the fields to be carried to the output dataset from memory\intersect
field_map_1 = arcpy.FieldMap()
field_map_2 = arcpy.FieldMap()
field_map_1.addInputField(intersect, source_geometry_id)
field_map_2.addInputField(intersect, DASYMETRIC_ESTIMATE)
field_mappings = arcpy.FieldMappings()
field_mappings.addFieldMap(field_map_1)
field_mappings.addFieldMap(field_map_2)
#Write memory\intersect to disk at location specified by user

arcpy.conversion.FeatureClassToFeatureClass(
    intersect, 
    os.path.dirname(output_dasymetric_mapping), 
    os.path.basename(output_dasymetric_mapping),
    field_mapping=field_mappings
)