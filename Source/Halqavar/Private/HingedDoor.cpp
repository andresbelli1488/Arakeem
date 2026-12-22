#include "HingedDoor.h"

#include "Components/StaticMeshComponent.h"
#include "HalqavarCharacter.h"
#include "Kismet/GameplayStatics.h"

namespace
{
	constexpr float OpenDegrees = 98.f;
	constexpr float SwingSeconds = 0.9f;
	constexpr float DoorwayDepth = 140.f;   // a door will not close on someone this near the threshold
}

AHingedDoor::AHingedDoor()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Threshold"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	LeftLeaf = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("LeftLeaf"));
	RightLeaf = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("RightLeaf"));
	for (UStaticMeshComponent* Leaf : { LeftLeaf.Get(), RightLeaf.Get() })
	{
		Leaf->SetupAttachment(RootComponent);
		Leaf->SetMobility(EComponentMobility::Movable);
		Leaf->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	}
}

void AHingedDoor::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	LeftLeaf->SetStaticMesh(LeafMesh);
	RightLeaf->SetStaticMesh(LeafMesh);
	LeftLeaf->SetRelativeLocation(FVector(0.f, -Width * 0.5f, 0.f));
	RightLeaf->SetRelativeLocation(FVector(0.f, Width * 0.5f, 0.f));
	Pose();
}

void AHingedDoor::Pose()
{
	// Ease in and out so the leaves feel heavy.
	const float Angle = SwingSign * OpenDegrees * FMath::SmoothStep(0.f, 1.f, Openness);
	LeftLeaf->SetRelativeRotation(FRotator(0.f, Angle, 0.f));
	RightLeaf->SetRelativeRotation(FRotator(0.f, 180.f - Angle, 0.f));
}

void AHingedDoor::SetLeavesSolid(bool bSolid)
{
	const ECollisionResponse Response = bSolid ? ECR_Block : ECR_Ignore;
	LeftLeaf->SetCollisionResponseToChannel(ECC_Pawn, Response);
	RightLeaf->SetCollisionResponseToChannel(ECC_Pawn, Response);
}

FVector AHingedDoor::GetUsePoint() const
{
	return GetActorLocation() + FVector(0.f, 0.f, 90.f);
}

FString AHingedDoor::GetPrompt() const
{
	return Target > 0.5f ? TEXT("Close door") : TEXT("Open door");
}

void AHingedDoor::Use(AHalqavarCharacter& User)
{
	const FVector Local = GetActorTransform().InverseTransformPosition(User.GetActorLocation());
	if (Target > 0.5f)
	{
		if (FMath::Abs(Local.X) < DoorwayDepth && FMath::Abs(Local.Y) < Width * 0.5f + 40.f)
		{
			return;
		}
		Target = 0.f;
	}
	else
	{
		Target = 1.f;
		if (Openness <= 0.f)
		{
			SwingSign = Local.X > 0.f ? 1.f : -1.f;   // leaves swing away from whoever pushes them
		}
	}
	SetLeavesSolid(false);   // leaves in motion pass through people instead of trapping them
	SetActorTickEnabled(true);
	if (Sound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, Sound, GetUsePoint());
	}
}

void AHingedDoor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Openness = FMath::FInterpConstantTo(Openness, Target, DeltaSeconds, 1.f / SwingSeconds);
	Pose();
	if (Openness == Target)
	{
		SetLeavesSolid(true);
		SetActorTickEnabled(false);
	}
}
