# -*- coding: utf-8 -*-

import os
import arcpy


class Toolbox(object):
    def __init__(self):
        """Define the toolbox (the name of the toolbox is the name of the
        .pyt file)."""

        # Standard python toolbox parameters
        self.label = "Dasymetric"
        self.alias = "Dasymetric"

        # List of tool classes associated with this toolbox
        self.tools = [IDM]


class IDM(object):
    def __init__(self):
        """Define the tool (tool name is the name of the class)."""

        # Standard python toolbox tool parameters
        self.label                  = "Intelligent Dasymetric Mapping (IDM)"
        self.description            = (
            "This tool implements the basic Intelligent Dasymetric ",
            "Mapping (IDM) method published by Jeremy Mennis "
            "& Torrin Hultgren (2006) in Cartography and Geographic ",
            "Information Science, Vol. 33, No. 3, pp. 179-194."
        )
        self.canRunInBackground     = False

        # Private internal tool variables
        self._dasymetric_estimate   = "Dasymetric_Estimate"
        self._weighted_area         = "Weighted_Area"

        # private internal class breaks symbology defintion (JSON)
        self._class_break_def_json   = (
            f'''JSONCLASSDEF={{
                "type": "classBreaksDef",
                "classificationField": "{self._dasymetric_estimate}",
                "classificationMethod": "esriClassifyNaturalBreaks",
                "breakCount": 8,
                "normalizationType": "esriNormalizeByField",
                "normalizationField": "Shape_Area",
                "baseSymbol": {{
                    "type": "esriSFS",
                    "style": "esriSFSSolid",
                    "color": [
                        0,
                        0,
                        0,
                        200
                    ],
                    "outline": {{
                        "type": "esriSLS",
                        "style": "esriSLSSolid",
                        "color": [
                            110,
                            110,
                            110,
                            255
                        ],
                        "width": 0.4
                    }}
                }},
                "colorRamp": {{
                    "type": "algorithmic",
                    "fromColor": [
                        245,
                        245,
                        0,
                    200
                    ],
                    "toColor": [
                        245,
                        0,
                        0,
                        200
                    ],
                    "algorithm": "esriHSVAlgorithm"
                }}
            }}'''
        )

    def getParameterInfo(self):
        """Define parameter definitions"""
        
        # Get parameters pertaining to the source statistic in IDM
        source_statistic_geometry = arcpy.Parameter(
            displayName="Source Statistic Geometry",
            name="source_statistic_geometry",
            datatype="GPFeatureLayer",
            parameterType="Required",
            direction="Input"
        )
        source_statistic_geometry.filter.list = ["Polygon"]

        source_geometry_id = arcpy.Parameter(
            displayName="Source Geometry ID Field",
            name="source_geometry_id",
            datatype="Field",
            parameterType="Required",
            direction="Input"
        )
        source_geometry_id.filter.list = ["Short", "Long", "Text"]
        source_geometry_id.parameterDependencies = [source_statistic_geometry.name]

        source_statistic = arcpy.Parameter(
            displayName="Source Statistic Field",
            name="source_statistic",
            datatype="Field",
            parameterType="Required",
            direction="Input"
        )
        source_statistic.filter.list = ["Short", "Long", "Double"]
        source_statistic.parameterDependencies = [source_statistic_geometry.name]

        # Get parameters pertaining to the ancillary density data in IDM
        ancillary_geometry = arcpy.Parameter(
            displayName="Ancillary Geometry",
            name="ancillary_geometry",
            datatype="GPFeatureLayer",
            parameterType="Required",
            direction="Input"
        )
        ancillary_geometry.filter.list = ["Polygon"]
        
        ancillary_density = arcpy.Parameter(
            displayName="Ancillary Density Field",
            name="ancillary_density",
            datatype="Field",
            parameterType="Required",
            direction="Input"
        )
        ancillary_density.filter.list = ["Short", "Long",  "Single", "Double"]
        ancillary_density.parameterDependencies = [ancillary_geometry.name]

        # Let the user set the output data location
        output_dasymetric_mapping = arcpy.Parameter(
            displayName="Output Dasymetric Mapping",
            name="output_dasymetric_mapping",
            datatype="GPFeatureLayer",
            parameterType="Required",
            direction="Output"
        )

        # Set the output data schema
        output_dasymetric_mapping.schema.featureTypeRule = "AsSpecified"
        output_dasymetric_mapping.schema.featureType = "Simple"
        output_dasymetric_mapping.schema.geometryTypeRule = "AsSpecified"
        output_dasymetric_mapping.schema.geometryType = "Polygon"
        output_est_field = arcpy.Field()
        output_est_field.name = self._dasymetric_estimate
        output_est_field.type = "DOUBLE"
        output_dasymetric_mapping.schema.additionalFields = [output_est_field]
        
        # Return a list of the obtained parameters
        return [
            source_statistic_geometry, 
            source_geometry_id,
            source_statistic,
            ancillary_geometry,
            ancillary_density,
            output_dasymetric_mapping
        ]

    def isLicensed(self):
        """Set whether tool is licensed to execute."""

        return True

    def updateParameters(self, parameters):
        """Modify the values and properties of parameters before internal
        validation is performed.  This method is called whenever a parameter
        has been changed."""
        
        return


    def updateMessages(self, parameters):
        """Modify the messages created by internal validation for each tool
        parameter.  This method is called after internal validation."""

        # Ensure the Source Statistic Geometry and Ancillary Geometry datasets are not the same
        if (parameters[0].ValueAsText == parameters[3].ValueAsText
            and (parameters[0].value is not None and parameters[3].value is not None)):
            
            same_dataset_warning = "The Source Statistic Geometry and Ancillary Geometry datasets are the same."
            parameters[0].setWarningMessage(same_dataset_warning)
            parameters[3].setWarningMessage(same_dataset_warning)

        # Ensure the Source Geometry ID and Source Statistic fields are not the same
        if (parameters[1].ValueAsText == parameters[2].ValueAsText
            and (parameters[1].value is not None and parameters[2].value is not None)):
            
            same_field_warning = "The Source Geometry ID Field and Source Statistic Field are the same."
            parameters[1].setWarningMessage(same_field_warning)
            parameters[2].setWarningMessage(same_field_warning)

        return

    def execute(self, parameters, messages):
        """The core logic of the tool."""

        # Assign names to parameters from class parameters parameter.
        source_statistic_geometry   = parameters[0].value
        source_geometry_id          = parameters[1].value
        source_statistic            = parameters[2].value
        ancillary_geometry          = parameters[3].value
        ancillary_density           = parameters[4].value
        output_dasymetric_mapping   = parameters[5].ValueAsText

        # Intersect source statistic geometry with ancillary density geometry
        arcpy.SetProgressorLabel("Intersecting source statistic geometry with ancillary density geometry..")
        intersect = arcpy.analysis.Intersect(
            [source_statistic_geometry,
            ancillary_geometry],
            r"in_memory\intersect"
        )

        # Find the weighed area of intersected features based on anciallary weighting scheme
        arcpy.SetProgressorLabel("Weighting intersected features based on anciallary densities..")
        arcpy.management.AddField(intersect, self._weighted_area, "DOUBLE")
        arcpy.management.CalculateField(
            intersect,
            self._weighted_area,
            f"!{ancillary_density}! * !SHAPE.AREA!"
        )
        sum_weighted_area = arcpy.analysis.Statistics(
            intersect, 
            r"in_memory\sum_weighted_area",
            [[self._weighted_area, "SUM"]],
            source_geometry_id
        )
        arcpy.management.JoinField(
            intersect,
            source_geometry_id,
            sum_weighted_area,
            source_geometry_id,
            [f"SUM_{self._weighted_area}"]
        )

        # Calculate intelligent dasymetric mapping estimate
        arcpy.SetProgressorLabel("Calculating intelligent dasymetric mapping estimate..")
        arcpy.management.AddField(intersect, self._dasymetric_estimate, "DOUBLE")
        arcpy.management.CalculateField(
            intersect,
            self._dasymetric_estimate,
            f"!{source_statistic}! * (!{self._weighted_area}! / !SUM_{self._weighted_area}!)"
        )

        # Write output dasymetric mapping features
        arcpy.SetProgressorLabel("Writing output dasymetric mapping features..")
        #Specify the fields to be carried to the output dataset from in_memory\intersect
        field_map_1 = arcpy.FieldMap()
        field_map_2 = arcpy.FieldMap()
        field_map_1.addInputField(intersect, source_geometry_id)
        field_map_2.addInputField(intersect, self._dasymetric_estimate)
        field_mappings = arcpy.FieldMappings()
        field_mappings.addFieldMap(field_map_1)
        field_mappings.addFieldMap(field_map_2)
        #Write in_memory\intersect to disk at location specified by user
        arcpy.conversion.FeatureClassToFeatureClass(
            intersect, 
            os.path.dirname(output_dasymetric_mapping),
            os.path.basename(output_dasymetric_mapping),
            field_mapping=field_mappings
        )

        #Set output symbology
        arcpy.SetParameterSymbology(5, self._class_break_def_json)
        return
