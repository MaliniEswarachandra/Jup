import pandas as pd
import numpy as np
import utils.common_functions as common_functions


def build_combined_campaigns_and_variants_dataframe(campaigns_df, campaigns_scores_df, variants_df):
   
   ''' Combine campaigns and variants data into a single dataframe '''

   ''' Define the expected columns for the combined dataframe '''
   campaigns_and_variants_at_monthly_capacity_cols = [
        'created_at',
        'targeted_date_start',
        'targeted_date_end',
        'id',
        'mod_id',
        'obfuscated_id',
        'type',
        'score_month',
        'strategy_dri',
        'build_dri',
        'uat_dri',
        'audience_dri',
        'audience_uat_dri',
        'audience_actual',
        'build_actual',
        'uat_actual',
        'audience_uat_actual',
        'audience_estimated',
        'build_estimated',
        'uat_estimated',
        'audience_uat_estimated',
        'total_estimated',
        'total_actual'
      ]
   ''' Process campaigns dataframe '''
   cs = campaigns_scores_df.copy()
   cs["type"] = "campaign"

   cs = cs.merge(campaigns_df[[
            'id',
            'created_at',
            'targeted_date_start',
            'targeted_date_end',
            'mod_id',
            'obfuscated_id',
            'strategy_dri',
            'build_dri',
            'uat_dri',
            'audience_dri',
            'audience_uat_dri'
   ]], on = 'id', how = 'left', suffixes = ('', '_from_campaign')
   )

   v = variants_df.copy()
   v = v.rename(columns={'campaign_id': 'id'})
   v["type"] = "variant"

   #Drop campaign columns if present in variants dataframe
   cols_to_drop_in_variants = [
        'created_at',
        'targeted_date_start',
        'targeted_date_end',
        'mod_id',
        'obfuscated_id',
        'strategy_dri',
        'build_dri',
        'uat_dri',
        'audience_dri',
        'audience_uat_dri'
    ]
   v = v.drop(columns=[col for col in cols_to_drop_in_variants if col in v.columns])

   ''' Merge campaign master data into variants dataframe '''

  # Merge campaign master data into variants dataframe
   v = v.merge(campaigns_df[[
            'id',
            'created_at',
            'targeted_date_start',
            'targeted_date_end',
            'mod_id',
            'obfuscated_id',
            'strategy_dri',
            'build_dri',
            'uat_dri',
            'audience_dri',
            'audience_uat_dri'
    ]], on = 'id', how = 'inner'
    )
#    v['audience_actual'] = None
#    v['audience_uat_actual'] = None
#    v['audience_estimated'] = None
#    v['audience_uat_estimated'] = None

   for col in campaigns_and_variants_at_monthly_capacity_cols:
        if col not in cs.columns:
            cs[col] = None
        if col not in v.columns:
            v[col] = None

   cs = cs[campaigns_and_variants_at_monthly_capacity_cols]
   v = v[campaigns_and_variants_at_monthly_capacity_cols]

   # Union both dataframes; exclude empty or all-NA frames to avoid FutureWarning
   frames = []
   for df in (cs, v):
       if df.empty:
           continue
       # Drop columns that are entirely NA in this frame to avoid all-NA entries
       df_clean = df.dropna(axis=1, how='all')
       # If after dropping rows that are all-NA the dataframe still has rows,
       # include it. This excludes dataframes that are entirely empty or all-NA.
       if df_clean.dropna(how='all').empty:
           continue
       frames.append(df_clean)

   if frames:
       combined_df = pd.concat(frames, ignore_index=True)
       # Ensure final dataframe has the expected columns (reintroduce any missing
       # columns as NA so downstream code sees a consistent schema).
       combined_df = combined_df.reindex(columns=campaigns_and_variants_at_monthly_capacity_cols)
   else:
       combined_df = pd.DataFrame(columns=campaigns_and_variants_at_monthly_capacity_cols)

   combined_df = combined_df.replace({np.nan: None})
   return combined_df


