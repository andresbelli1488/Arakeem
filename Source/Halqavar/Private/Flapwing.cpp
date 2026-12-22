#include "Flapwing.h"

#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "HalqavarCharacter.h"

namespace
{
	const FVector HullExtent(420.f, 125.f, 135.f);
	constexpr float CruiseSpeed = 3200.f;
	constexpr float BoostSpeed = 8500.f;
	constexpr float ClimbSpeed = 1500.f;
	constexpr float TurnRate = 62.f;
	constexpr float Gravity = 900.f;
	constexpr float WalkableZ = 0.7f;
	constexpr float Ceiling = 120000.f;
	constexpr float WorldRadius = 550000.f;   // keeps the aircraft over the modelled desert
}

AFlapwing::AFlapwing()
{
	PrimaryActorTick.bCanEverTick = true;

	Hull = CreateDefaultSubobject<UBoxComponent>(TEXT("Hull"));
	Hull->InitBoxExtent(HullExtent);
	Hull->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Hull->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Hull->CanCharacterStepUpOn = ECB_No;
	RootComponent = Hull;

	Frame = CreateDefaultSubobject<USceneComponent>(TEXT("Frame"));
	Frame->SetupAttachment(Hull);
	Frame->SetRelativeLocation(FVector(0.f, 0.f, -HullExtent.Z));

	auto AddPart = [this](const TCHAR* Name)
	{
		UStaticMeshComponent* Part = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Part->SetupAttachment(Frame);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		return Part;
	};
	Body = AddPart(TEXT("Body"));
	LeftWing = AddPart(TEXT("LeftWing"));
	RightWing = AddPart(TEXT("RightWing"));
	Tail = AddPart(TEXT("Tail"));

	WingAudio = CreateDefaultSubobject<UAudioComponent>(TEXT("WingAudio"));
	WingAudio->SetupAttachment(Hull);
	WingAudio->bAutoActivate = false;
}

void AFlapwing::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Body->SetStaticMesh(BodyMesh);
	LeftWing->SetStaticMesh(LeftWingMesh);
	RightWing->SetStaticMesh(RightWingMesh);
	Tail->SetStaticMesh(TailMesh);
	RightWing->SetRelativeLocation(WingRoot);
	LeftWing->SetRelativeLocation(WingRoot * FVector(1.f, -1.f, 1.f));
	Tail->SetRelativeLocation(TailRoot);
	WingAudio->SetSound(WingSound);
}

void AFlapwing::Use(AHalqavarCharacter& User)
{
	if (!Pilot)
	{
		User.Board(*this);
	}
}

void AFlapwing::SetPilot(AHalqavarCharacter* InPilot)
{
	Pilot = InPilot;
	Input = FVector::ZeroVector;
	if (Pilot)
	{
		WingAudio->FadeIn(0.8f, 0.5f);
	}
	else
	{
		WingAudio->FadeOut(1.2f, 0.f);
	}
}

void AFlapwing::Steer(float Forward, float Turn, float Climb, bool bBoost)
{
	Input = FVector(FMath::Clamp(Forward, -1.f, 1.f), FMath::Clamp(Turn, -1.f, 1.f), FMath::Clamp(Climb, -1.f, 1.f));
	bBoosting = bBoost;
}

FTransform AFlapwing::GetSeat() const
{
	return FTransform(Seat) * Frame->GetComponentTransform();
}

float AFlapwing::GetHeight() const
{
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(FlapwingHeight), false, this);
	Params.AddIgnoredActor(Pilot);
	const FVector Belly = GetActorLocation() - FVector(0.f, 0.f, HullExtent.Z);
	return GetWorld()->LineTraceSingleByChannel(Hit, Belly + FVector(0.f, 0.f, 50.f), Belly - FVector(0.f, 0.f, 200000.f), ECC_Visibility, Params)
		? FMath::Max(0.f, Hit.Distance - 50.f) : 200000.f;
}

void AFlapwing::MoveAndSlide(const FVector& Delta)
{
	FVector Remaining = Delta;
	for (int32 Pass = 0; Pass < 3 && !Remaining.IsNearlyZero(0.01f); ++Pass)
	{
		FHitResult Hit;
		AddActorWorldOffset(Remaining, true, &Hit);
		if (!Hit.bBlockingHit)
		{
			return;
		}
		if (Hit.bStartPenetrating)
		{
			AddActorWorldOffset(Hit.Normal * (Hit.PenetrationDepth + 1.f), false, nullptr, ETeleportType::TeleportPhysics);
			continue;
		}
		if (Hit.Normal.Z > WalkableZ && Velocity.Z <= 0.f)
		{
			bGrounded = true;
			GroundNormal = Hit.ImpactNormal.Z > WalkableZ ? Hit.ImpactNormal : FVector::UpVector;
		}
		Remaining = FVector::VectorPlaneProject(Remaining * (1.f - Hit.Time), Hit.Normal);
		Velocity = FVector::VectorPlaneProject(Velocity, Hit.Normal);
	}
}

void AFlapwing::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Step = FMath::Min(DeltaSeconds, 0.05f);
	if (!Pilot && bGrounded)
	{
		if (FlapStrength > 0.01f)
		{
			Animate(Step, 0.f);
		}
		return;
	}

	const bool bAirborne = !bGrounded;
	YawRate = FMath::FInterpTo(YawRate, Input.Y * TurnRate * (bAirborne ? 1.f : 0.35f), Step, 3.5f);
	AddActorWorldRotation(FRotator(0.f, YawRate * Step, 0.f));

	const float Speed = (bBoosting ? BoostSpeed : CruiseSpeed) * (Input.X < 0.f ? 0.3f : 1.f) * (bAirborne ? 1.f : 0.06f);
	const FVector WantFlat = GetActorForwardVector() * Input.X * Speed;
	const FVector Flat = FMath::VInterpTo(FVector(Velocity.X, Velocity.Y, 0.f), WantFlat, Step, bAirborne ? 1.1f : 5.f);
	float Vertical = Velocity.Z;
	if (Pilot && (bAirborne || Input.Z > 0.f))
	{
		Vertical = FMath::FInterpTo(Vertical, Input.Z * ClimbSpeed, Step, 2.2f);
	}
	else
	{
		Vertical = FMath::Max(Vertical - Gravity * Step, -2000.f);
	}
	Velocity = FVector(Flat.X, Flat.Y, Vertical);
	if (GetActorLocation().Z > Ceiling)
	{
		Velocity.Z = FMath::Min(Velocity.Z, 0.f);
	}
	const FVector Outward = GetActorLocation().GetSafeNormal2D();
	if (GetActorLocation().Size2D() > WorldRadius && (Velocity | Outward) > 0.f)
	{
		Velocity = FVector::VectorPlaneProject(Velocity, Outward);
	}

	const bool bWasGrounded = bGrounded;
	bGrounded = false;
	MoveAndSlide(Velocity * Step);
	if (bWasGrounded && !bGrounded && Input.Z <= 0.f)
	{
		// Stay settled on the ground instead of flickering between landed and airborne.
		const float Before = Velocity.Z;
		Velocity.Z = -100.f;
		MoveAndSlide(FVector(0.f, 0.f, -20.f));
		Velocity.Z = bGrounded ? 0.f : Before;
	}
	Animate(Step, Pilot ? 0.35f + 0.65f * FMath::Max(Input.Z, Input.Size2D() * (bBoosting ? 1.f : 0.6f)) : 0.f);
}

void AFlapwing::Animate(float DeltaSeconds, float Effort)
{
	const float Lift = bGrounded ? FMath::Min(Effort, 0.15f) : Effort;
	FlapStrength = FMath::FInterpTo(FlapStrength, Lift, DeltaSeconds, 2.5f);
	FlapPhase = FMath::Fmod(FlapPhase + DeltaSeconds * UE_TWO_PI * (1.1f + 1.9f * FlapStrength), UE_TWO_PI);

	// Fast downstroke, slower recovery; the wing also twists so it bites on the way down.
	const float Beat = FMath::Sin(FlapPhase + 0.35f * FMath::Sin(FlapPhase));
	const float Rest = bGrounded ? 11.f : 7.f;   // parked wings sit high enough to stand under
	const float Flap = Rest + Beat * 34.f * FlapStrength;
	const float Twist = -9.f * FMath::Cos(FlapPhase) * FlapStrength;
	// Unreal's roll turns +Y downwards when positive, so the right wing rises on negative roll.
	RightWing->SetRelativeRotation(FRotator(Twist, 0.f, -Flap));
	LeftWing->SetRelativeRotation(FRotator(Twist, 0.f, Flap));

	const float SpeedShare = Velocity.Size2D() / BoostSpeed;
	Tail->SetRelativeRotation(FRotator(-Input.Z * 10.f + Beat * 4.f * FlapStrength, -YawRate * 0.25f, 0.f));
	WingAudio->SetPitchMultiplier(0.75f + 0.5f * FlapStrength);

	FRotator Attitude(Velocity.Z / ClimbSpeed * 11.f - SpeedShare * 9.f, 0.f, YawRate * 0.5f);
	if (bGrounded)
	{
		const FVector Local = GetActorTransform().InverseTransformVectorNoScale(GroundNormal);
		Attitude = FRotationMatrix::MakeFromZX(Local, FVector::ForwardVector).Rotator();
	}
	Frame->SetRelativeRotation(FMath::RInterpTo(Frame->GetRelativeRotation(), Attitude, DeltaSeconds, 3.f));
	const float Bob = bGrounded ? 0.f : -Beat * 14.f * FlapStrength;
	Frame->SetRelativeLocation(FVector(0.f, 0.f, -HullExtent.Z + Bob));
}

bool AFlapwing::FindExit(float Radius, float HalfHeight, const AActor* Leaver, FVector& OutLocation) const
{
	FCollisionQueryParams Params(SCENE_QUERY_STAT(FlapwingExit), false, this);
	Params.AddIgnoredActor(Leaver);
	const FCollisionShape Capsule = FCollisionShape::MakeCapsule(Radius, HalfHeight);
	for (const FVector2D Side : { FVector2D(60.f, -230.f), FVector2D(60.f, 230.f), FVector2D(540.f, 0.f), FVector2D(-540.f, 0.f) })
	{
		const FVector Above = GetActorTransform().TransformPosition(FVector(Side.X, Side.Y, 150.f));
		FHitResult Hit;
		if (GetWorld()->SweepSingleByChannel(Hit, Above, Above - FVector(0.f, 0.f, 600.f), FQuat::Identity, ECC_Pawn, Capsule, Params)
			&& !Hit.bStartPenetrating && Hit.ImpactNormal.Z > WalkableZ)
		{
			OutLocation = Hit.Location + FVector(0.f, 0.f, 3.f);
			return true;
		}
	}
	return false;
}
