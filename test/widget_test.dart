import 'package:flutter_test/flutter_test.dart';

import 'package:f1_predictor/src/app.dart';

void main() {
  testWidgets('Dashboard renders main heading', (WidgetTester tester) async {
    await tester.pumpWidget(const F1PredictorApp());
    expect(find.text('F1 RACE PREDICTOR'), findsOneWidget);
    expect(find.text('Pit Wall Connection'), findsOneWidget);
  });
}
