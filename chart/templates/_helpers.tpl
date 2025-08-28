{{/*
    Define current tag
    */}}
    {{- define "release.tag" -}}
    {{- $tagStream := .Values.tag_stream }}
    
    {{- if eq $tagStream "main" }}
    {{- printf "prod-sha-%s" ( .Values.mainRevision | toString ) }}
    {{- end}}
    
    {{- if eq $tagStream "dev" }}
    {{- printf "develop-sha-%s" ( .Values.developRevision | toString ) }}
    {{- end}}
    
    {{- if eq $tagStream "prd" }}
    {{- printf .Values.latestGitTag }}
    {{- end}}
    
    
    {{- end }}