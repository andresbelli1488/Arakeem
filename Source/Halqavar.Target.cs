using UnrealBuildTool;

public class HalqavarTarget : TargetRules
{
	public HalqavarTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("Halqavar");
	}
}
