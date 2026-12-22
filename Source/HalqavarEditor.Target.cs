using UnrealBuildTool;

public class HalqavarEditorTarget : TargetRules
{
	public HalqavarEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("Halqavar");
	}
}
